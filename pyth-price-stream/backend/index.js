import { HermesClient } from '@pythnetwork/hermes-client';
import express from 'express';
import cors from 'cors';
import { WebSocket, WebSocketServer } from 'ws';
import http from 'http';

// Constants
const PORT = process.env.PORT || 3000;
const WS_PORT = process.env.WS_PORT || 8080;

// SOL/USD price feed ID from Pyth Network
const SOL_USD_PRICE_ID = 'ef0d8b6fda2ceba41da15d4095d1da392a0d2f8ed0c6c7bc0f4cfac8c280b56d';

// Price data storage
let currentPrice = null;
let priceHistory = [];
let ohlcData = new Map(); // stores OHLC data for different timeframes
const MAX_HISTORY = 1000;

// WebSocket clients
let wsClients = new Set();

// Initialize Express app
const app = express();
app.use(cors());
app.use(express.json());

// Create HTTP server
const server = http.createServer(app);

// Create WebSocket server
const wss = new WebSocketServer({ port: WS_PORT });

console.log(`Starting SOL/USD Price Streaming Server...`);

// Initialize Pyth Hermes client
const pythClient = new HermesClient('https://hermes.pyth.network');

// OHLC calculation class
class OHLCCalculator {
    constructor() {
        this.intervals = new Map();
        this.timeframes = ['1m', '5m', '15m', '1h'];
        this.initIntervals();
    }

    initIntervals() {
        this.timeframes.forEach(tf => {
            this.intervals.set(tf, {
                open: null,
                high: null,
                low: null,
                close: null,
                volume: 0,
                timestamp: null,
                intervalMs: this.getIntervalMs(tf)
            });
        });
    }

    getIntervalMs(timeframe) {
        const multipliers = {
            '1m': 60 * 1000,
            '5m': 5 * 60 * 1000,
            '15m': 15 * 60 * 1000,
            '1h': 60 * 60 * 1000
        };
        return multipliers[timeframe] || 60 * 1000;
    }

    updatePrice(price, timestamp) {
        this.timeframes.forEach(tf => {
            const interval = this.intervals.get(tf);
            const intervalMs = interval.intervalMs;
            const intervalStart = Math.floor(timestamp / intervalMs) * intervalMs;

            // Check if we need to start a new interval
            if (!interval.timestamp || interval.timestamp !== intervalStart) {
                // Save previous interval if it exists
                if (interval.timestamp && interval.open !== null) {
                    this.saveOHLCCandle(tf, {
                        timestamp: interval.timestamp,
                        open: interval.open,
                        high: interval.high,
                        low: interval.low,
                        close: interval.close,
                        volume: interval.volume
                    });
                }

                // Start new interval
                interval.timestamp = intervalStart;
                interval.open = price;
                interval.high = price;
                interval.low = price;
                interval.close = price;
                interval.volume = 1;
            } else {
                // Update existing interval
                interval.high = Math.max(interval.high, price);
                interval.low = Math.min(interval.low, price);
                interval.close = price;
                interval.volume += 1;
            }
        });
    }

    saveOHLCCandle(timeframe, candle) {
        if (!ohlcData.has(timeframe)) {
            ohlcData.set(timeframe, []);
        }
        const candles = ohlcData.get(timeframe);
        candles.push(candle);
        
        // Keep only last 200 candles for each timeframe
        if (candles.length > 200) {
            candles.shift();
        }
    }

    getCurrentOHLC(timeframe) {
        const interval = this.intervals.get(timeframe);
        if (!interval.timestamp || interval.open === null) return null;
        
        return {
            timestamp: interval.timestamp,
            open: interval.open,
            high: interval.high,
            low: interval.low,
            close: interval.close,
            volume: interval.volume
        };
    }
}

const ohlcCalculator = new OHLCCalculator();

// WebSocket connection handler
wss.on('connection', (ws) => {
    console.log('New WebSocket client connected');
    wsClients.add(ws);

    // Send current price on connection
    if (currentPrice) {
        ws.send(JSON.stringify({
            type: 'price_update',
            data: currentPrice
        }));
    }

    // Send recent price history
    if (priceHistory.length > 0) {
        ws.send(JSON.stringify({
            type: 'price_history',
            data: priceHistory.slice(-50) // Last 50 prices
        }));
    }

    ws.on('close', () => {
        console.log('WebSocket client disconnected');
        wsClients.delete(ws);
    });

    ws.on('error', (error) => {
        console.error('WebSocket error:', error);
        wsClients.delete(ws);
    });
});

// Broadcast to all WebSocket clients
function broadcast(data) {
    const message = JSON.stringify(data);
    wsClients.forEach(client => {
        if (client.readyState === WebSocket.OPEN) {
            client.send(message);
        }
    });
}

// Process price update from Pyth
function processPriceUpdate(priceUpdate) {
    const timestamp = Date.now();
    const rawPrice = Number(priceUpdate.price.price);
    const exponent = priceUpdate.price.expo;
    const price = rawPrice * Math.pow(10, exponent);
    const confidence = Number(priceUpdate.price.conf) * Math.pow(10, exponent);

    // Calculate price change
    let change24h = 0;
    let changePercent = 0;
    
    if (priceHistory.length > 0) {
        const previousPrice = priceHistory[priceHistory.length - 1]?.price;
        if (previousPrice) {
            change24h = price - previousPrice;
            changePercent = (change24h / previousPrice) * 100;
        }
    }

    const processedPrice = {
        symbol: 'SOL/USD',
        price: parseFloat(price.toFixed(6)),
        confidence: parseFloat(confidence.toFixed(6)),
        timestamp: timestamp,
        publishTime: priceUpdate.price.publish_time * 1000,
        change24h: parseFloat(change24h.toFixed(6)),
        changePercent: parseFloat(changePercent.toFixed(2))
    };

    // Update current price
    currentPrice = processedPrice;

    // Add to price history
    priceHistory.push(processedPrice);
    if (priceHistory.length > MAX_HISTORY) {
        priceHistory.shift();
    }

    // Update OHLC data
    ohlcCalculator.updatePrice(price, timestamp);

    // Broadcast to WebSocket clients
    broadcast({
        type: 'price_update',
        data: processedPrice
    });

    console.log(`SOL/USD: $${processedPrice.price} (${processedPrice.changePercent > 0 ? '+' : ''}${processedPrice.changePercent}%)`);
}

// Start Pyth price streaming
async function startPythStream() {
    try {
        console.log('Connecting to Pyth Hermes...');
        const eventSource = await pythClient.getPriceUpdatesStream([SOL_USD_PRICE_ID], { parsed: true });

        eventSource.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.parsed && data.parsed.length > 0) {
                    const priceUpdate = data.parsed[0]; // SOL/USD is the first (and only) item
                    processPriceUpdate(priceUpdate);
                }
            } catch (error) {
                console.error('Error processing price update:', error);
            }
        };

        eventSource.onerror = (error) => {
            console.error('Pyth stream error:', error);
            // Attempt to reconnect after 5 seconds
            setTimeout(() => {
                console.log('Attempting to reconnect to Pyth...');
                startPythStream();
            }, 5000);
        };

        console.log('Successfully connected to Pyth price stream');

    } catch (error) {
        console.error('Failed to connect to Pyth:', error);
        // Retry after 10 seconds
        setTimeout(startPythStream, 10000);
    }
}

// REST API Endpoints
app.get('/api/health', (req, res) => {
    res.json({ 
        status: 'ok', 
        timestamp: new Date().toISOString(),
        connected: currentPrice !== null
    });
});

app.get('/api/price/latest', (req, res) => {
    if (!currentPrice) {
        return res.status(404).json({ error: 'No price data available' });
    }
    res.json(currentPrice);
});

app.get('/api/price/history', (req, res) => {
    const limit = parseInt(req.query.limit) || 100;
    const limitedHistory = priceHistory.slice(-Math.min(limit, MAX_HISTORY));
    res.json(limitedHistory);
});

app.get('/api/ohlc/:timeframe', (req, res) => {
    const { timeframe } = req.params;
    
    if (!['1m', '5m', '15m', '1h'].includes(timeframe)) {
        return res.status(400).json({ error: 'Invalid timeframe. Use: 1m, 5m, 15m, 1h' });
    }

    const candles = ohlcData.get(timeframe) || [];
    const currentCandle = ohlcCalculator.getCurrentOHLC(timeframe);
    
    // Include current incomplete candle if it exists
    const response = [...candles];
    if (currentCandle) {
        response.push(currentCandle);
    }

    res.json(response);
});

app.get('/api/stats', (req, res) => {
    res.json({
        connectedClients: wsClients.size,
        priceHistoryCount: priceHistory.length,
        lastUpdate: currentPrice?.timestamp || null,
        ohlcCandles: {
            '1m': ohlcData.get('1m')?.length || 0,
            '5m': ohlcData.get('5m')?.length || 0,
            '15m': ohlcData.get('15m')?.length || 0,
            '1h': ohlcData.get('1h')?.length || 0
        }
    });
});

// Start the server
server.listen(PORT, () => {
    console.log(`HTTP server running on port ${PORT}`);
    console.log(`WebSocket server running on port ${WS_PORT}`);
    console.log(`Health check: http://localhost:${PORT}/api/health`);
    console.log(`Latest price: http://localhost:${PORT}/api/price/latest`);
});

// Start Pyth streaming
startPythStream();

// Graceful shutdown
process.on('SIGTERM', () => {
    console.log('Shutting down gracefully...');
    server.close(() => {
        console.log('HTTP server closed');
        wss.close(() => {
            console.log('WebSocket server closed');
            process.exit(0);
        });
    });
});

process.on('SIGINT', () => {
    console.log('Shutting down gracefully...');
    server.close(() => {
        console.log('HTTP server closed');
        wss.close(() => {
            console.log('WebSocket server closed');
            process.exit(0);
        });
    });
});