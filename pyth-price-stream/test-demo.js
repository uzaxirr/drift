#!/usr/bin/env node

// Demo script to test the SOL/USD price streaming application
// Run this after starting the backend server

import WebSocket from 'ws';

console.log('🚀 SOL/USD Real-Time Price Stream Demo\n');

// Test REST API endpoints
async function testRestAPI() {
    console.log('📊 Testing REST API endpoints...');
    
    try {
        // Health check
        const healthResponse = await fetch('http://localhost:3000/api/health');
        const health = await healthResponse.json();
        console.log('✅ Health:', health.status, '- Connected:', health.connected);

        // Latest price
        const priceResponse = await fetch('http://localhost:3000/api/price/latest');
        const price = await priceResponse.json();
        console.log(`💰 Latest Price: $${price.price.toFixed(4)} (${price.changePercent >= 0 ? '+' : ''}${price.changePercent.toFixed(2)}%)`);

        // Price history
        const historyResponse = await fetch('http://localhost:3000/api/price/history?limit=5');
        const history = await historyResponse.json();
        console.log(`📈 Price History: ${history.length} recent updates available`);

        // OHLC data
        const ohlcResponse = await fetch('http://localhost:3000/api/ohlc/1m');
        const ohlc = await ohlcResponse.json();
        console.log(`📊 OHLC Candles: ${ohlc.length} 1-minute candles available`);

        // Stats
        const statsResponse = await fetch('http://localhost:3000/api/stats');
        const stats = await statsResponse.json();
        console.log(`📈 Server Stats: ${stats.connectedClients} connected clients, ${stats.priceHistoryCount} price updates`);

    } catch (error) {
        console.error('❌ REST API Error:', error.message);
    }
}

// Test WebSocket connection
function testWebSocket() {
    console.log('\n🔌 Testing WebSocket connection...');
    
    const ws = new WebSocket('ws://localhost:8080');
    let updateCount = 0;
    
    ws.on('open', () => {
        console.log('✅ WebSocket connected successfully');
        console.log('📡 Listening for real-time price updates...\n');
    });
    
    ws.on('message', (data) => {
        try {
            const message = JSON.parse(data);
            
            if (message.type === 'price_update') {
                updateCount++;
                const priceData = message.data;
                const timestamp = new Date(priceData.timestamp).toLocaleTimeString();
                const changeIndicator = priceData.changePercent >= 0 ? '📈' : '📉';
                
                console.log(`${changeIndicator} [${timestamp}] SOL/USD: $${priceData.price.toFixed(4)} (${priceData.changePercent >= 0 ? '+' : ''}${priceData.changePercent.toFixed(2)}%) ±$${priceData.confidence.toFixed(4)}`);
                
                // Stop after 10 updates for demo
                if (updateCount >= 10) {
                    console.log(`\n✨ Demo complete! Received ${updateCount} real-time price updates.`);
                    console.log('🎯 Frontend Demo: Open frontend/index.html in your browser to see the full interface!');
                    ws.close();
                    process.exit(0);
                }
            } else if (message.type === 'price_history') {
                console.log(`📚 Received ${message.data.length} historical price points`);
            }
            
        } catch (error) {
            console.error('❌ WebSocket message error:', error.message);
        }
    });
    
    ws.on('error', (error) => {
        console.error('❌ WebSocket error:', error.message);
    });
    
    ws.on('close', () => {
        console.log('🔌 WebSocket connection closed');
    });
}

// Run the demo
async function runDemo() {
    console.log('🔍 Checking if backend server is running...');
    
    try {
        const response = await fetch('http://localhost:3000/api/health');
        if (response.ok) {
            console.log('✅ Backend server is running!\n');
            await testRestAPI();
            testWebSocket();
        } else {
            throw new Error('Server not responding');
        }
    } catch (error) {
        console.error('❌ Backend server is not running!');
        console.log('📋 To start the backend server:');
        console.log('   cd backend && npm start');
        process.exit(1);
    }
}

// Handle graceful exit
process.on('SIGINT', () => {
    console.log('\n👋 Demo stopped by user');
    process.exit(0);
});

// Run the demo
runDemo();