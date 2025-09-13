# SOL/USD Price Stream Backend

Real-time price streaming backend server using Pyth Network's Hermes API.

## Architecture Overview

```
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│   Pyth Network │───→│   Backend    │───→│   Frontend      │
│   Hermes API    │    │   Server     │    │   WebSocket     │
└─────────────────┘    └──────────────┘    └─────────────────┘
        │                       │                      │
        │                       ├─ HTTP API           │
        └─ Server-Sent Events   ├─ WebSocket Server   │
                                └─ OHLC Aggregation   │
```

## Features

### Core Functionality
- **Pyth Integration**: Real-time connection to Hermes streaming API
- **WebSocket Broadcasting**: Distributes price updates to connected clients
- **OHLC Aggregation**: Real-time calculation of candlestick data
- **REST API**: HTTP endpoints for current and historical data
- **Error Recovery**: Automatic reconnection and error handling

### Data Processing
- **Price Normalization**: Handles Pyth's exponential price format
- **Confidence Intervals**: Processes price confidence data
- **Change Calculation**: Computes 24h price changes and percentages
- **History Management**: Maintains rolling buffer of price history

### Performance Features
- **Memory Efficient**: Circular buffer for price history (max 1000 entries)
- **Concurrent Connections**: Supports multiple WebSocket clients
- **Non-blocking I/O**: Asynchronous event-driven architecture
- **Graceful Shutdown**: Proper cleanup on server termination

## Installation

```bash
npm install
```

### Dependencies

- **@pythnetwork/hermes-client**: Official Pyth Network client
- **express**: HTTP server framework
- **cors**: Cross-origin resource sharing
- **ws**: WebSocket implementation
- **dotenv**: Environment variable management

## Configuration

### Environment Variables

```bash
# Server Configuration
PORT=3000                    # HTTP server port
WS_PORT=8080                # WebSocket server port
NODE_ENV=production         # Environment mode

# Optional Pyth Configuration
PYTH_HERMES_URL=https://hermes.pyth.network  # Default Hermes endpoint
```

### Price Feed Configuration

```javascript
// SOL/USD Price Feed ID (Pyth Network)
const SOL_USD_PRICE_ID = 'ef0d8b6fda2ceba41da15d4095d1da392a0d2f8ed0c6c7bc0f4cfac8c280b56d';
```

## API Reference

### HTTP Endpoints

#### GET /api/health
Health check endpoint with connection status.

**Response:**
```json
{
  "status": "ok",
  "timestamp": "2023-10-18T12:00:00.000Z",
  "connected": true
}
```

#### GET /api/price/latest
Returns the most recent SOL/USD price data.

**Response:**
```json
{
  "symbol": "SOL/USD",
  "price": 187.2134,
  "confidence": 0.1523,
  "timestamp": 1634567890123,
  "publishTime": 1634567890000,
  "change24h": 2.45,
  "changePercent": 1.32
}
```

#### GET /api/price/history
Returns historical price data.

**Query Parameters:**
- `limit` (optional): Number of entries to return (default: 100, max: 1000)

**Response:**
```json
[
  {
    "symbol": "SOL/USD",
    "price": 187.2134,
    "confidence": 0.1523,
    "timestamp": 1634567890123,
    "publishTime": 1634567890000,
    "change24h": 2.45,
    "changePercent": 1.32
  }
]
```

#### GET /api/ohlc/:timeframe
Returns OHLC (candlestick) data for the specified timeframe.

**Path Parameters:**
- `timeframe`: `1m`, `5m`, `15m`, or `1h`

**Response:**
```json
[
  {
    "timestamp": 1634567880000,
    "open": 186.50,
    "high": 187.25,
    "low": 186.45,
    "close": 187.21,
    "volume": 1543
  }
]
```

#### GET /api/stats
Returns server statistics and metrics.

**Response:**
```json
{
  "connectedClients": 5,
  "priceHistoryCount": 245,
  "lastUpdate": 1634567890123,
  "ohlcCandles": {
    "1m": 60,
    "5m": 48,
    "15m": 32,
    "1h": 24
  }
}
```

### WebSocket Events

Connect to `ws://localhost:8080` to receive real-time updates.

#### Message Types

**price_update**
```json
{
  "type": "price_update",
  "data": {
    "symbol": "SOL/USD",
    "price": 187.2134,
    "confidence": 0.1523,
    "timestamp": 1634567890123,
    "publishTime": 1634567890000,
    "change24h": 2.45,
    "changePercent": 1.32
  }
}
```

**price_history** (sent on connection)
```json
{
  "type": "price_history",
  "data": [
    // Array of recent price updates
  ]
}
```

## Data Flow

### Price Processing Pipeline

1. **Pyth Connection**: Connect to Hermes streaming endpoint
2. **Raw Data Reception**: Receive Server-Sent Events from Hermes
3. **Data Parsing**: Parse JSON price update messages
4. **Price Normalization**: Apply exponential formatting: `price * 10^expo`
5. **Change Calculation**: Calculate 24h change against previous price
6. **History Update**: Add to circular buffer, maintain max 1000 entries
7. **OHLC Update**: Update candlestick data for all timeframes
8. **Broadcasting**: Send to all connected WebSocket clients

### OHLC Calculation

The server maintains real-time OHLC (Open, High, Low, Close) data for multiple timeframes:

- **1m**: 1-minute candles
- **5m**: 5-minute candles  
- **15m**: 15-minute candles
- **1h**: 1-hour candles

Each price update triggers:
1. Interval boundary check (new candle vs. existing candle)
2. OHLC value updates (open, high, low, close)
3. Volume increment
4. Historical candle storage (max 200 per timeframe)

## Error Handling

### Connection Recovery
- **Automatic Reconnection**: 5 attempts with 5-second intervals
- **Exponential Backoff**: Increasing delay between failed attempts
- **Connection Status Tracking**: Real-time status reporting to clients

### Data Validation
- **Price Range Validation**: Sanity checks on price values
- **Timestamp Validation**: Ensures chronological order
- **Confidence Bounds**: Validates confidence interval data

### Graceful Degradation
- **Partial Data Handling**: Continues operation with incomplete data
- **Memory Protection**: Automatic cleanup of old data
- **Resource Management**: Proper cleanup of WebSocket connections

## Monitoring

### Logging

```javascript
// Connection events
console.log('Successfully connected to Pyth price stream');
console.error('Pyth stream error:', error);

// Price updates
console.log(`SOL/USD: $${price} (${changePercent}%)`);

// Client connections
console.log('New WebSocket client connected');
console.log('WebSocket client disconnected');
```

### Health Monitoring

Monitor these endpoints for service health:
- `/api/health` - Overall service status
- `/api/stats` - Performance metrics
- WebSocket connection count
- Last update timestamp

## Performance Tuning

### Memory Management
- **Circular Buffers**: Prevent memory leaks with fixed-size arrays
- **Efficient Broadcasting**: Single message creation for multiple clients
- **Garbage Collection**: Proper object cleanup and reference management

### Network Optimization
- **Connection Pooling**: Reuse WebSocket connections
- **Message Batching**: Group rapid updates when appropriate
- **Compression**: Enable WebSocket compression for large payloads

### CPU Optimization
- **Event-driven Architecture**: Non-blocking I/O operations
- **Minimal Processing**: Lightweight price calculations
- **Async Operations**: Prevent blocking the event loop

## Deployment

### Production Setup

```bash
# Install dependencies
npm ci --production

# Set environment variables
export NODE_ENV=production
export PORT=3000
export WS_PORT=8080

# Start with process manager
pm2 start index.js --name sol-price-stream
```

### Docker Deployment

```dockerfile
FROM node:18-alpine

WORKDIR /app
COPY package*.json ./
RUN npm ci --production

COPY . .
EXPOSE 3000 8080

CMD ["npm", "start"]
```

### Load Balancing

For high-availability deployments:
- Use multiple backend instances
- Implement sticky sessions for WebSocket connections
- Consider Redis pub/sub for multi-instance coordination

## Troubleshooting

### Common Issues

**Connection Failed**
```bash
# Check Hermes API availability
curl https://hermes.pyth.network/v2/updates/price/latest?ids[]=ef0d8b6fda2ceba41da15d4095d1da392a0d2f8ed0c6c7bc0f4cfac8c280b56d
```

**WebSocket Connection Issues**
```bash
# Test WebSocket connection
wscat -c ws://localhost:8080
```

**Memory Usage**
```bash
# Monitor memory usage
node --max-old-space-size=1024 index.js
```

### Debug Mode

Enable detailed logging:
```bash
DEBUG=* npm start
```

## Development

### Local Development

```bash
# Start with auto-restart
npm install -g nodemon
nodemon index.js

# Or use npm script
npm run dev
```

### Testing

```bash
# Manual API testing
curl http://localhost:3000/api/health
curl http://localhost:3000/api/price/latest
curl http://localhost:3000/api/price/history?limit=10

# WebSocket testing
npm install -g wscat
wscat -c ws://localhost:8080
```

## Architecture Decisions

### Why Server-Sent Events from Hermes?
- **Real-time Updates**: Sub-second latency for price data
- **Automatic Reconnection**: Built-in retry mechanisms
- **Reliable Delivery**: HTTP-based, works through firewalls
- **Structured Data**: JSON format with parsing guarantees

### Why WebSocket for Client Communication?
- **Bi-directional**: Future support for client commands
- **Low Latency**: Minimal overhead for real-time updates
- **Connection Management**: Easy client tracking and broadcasting
- **Browser Support**: Universal client-side support

### Why In-Memory Storage?
- **Speed**: No database I/O latency for real-time updates
- **Simplicity**: No external dependencies for demo/POC
- **Scalability**: Easy to replace with persistent storage later
- **Cost**: No database infrastructure required

---

**For questions or issues, please refer to the main project README or create an issue.**