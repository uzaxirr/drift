// WebSocket connection and state management
class PriceStreamApp {
    constructor() {
        this.ws = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectInterval = 5000;
        this.chart = null;
        this.currentTimeframe = '1m';
        this.priceHistory = [];
        this.alerts = [];
        this.updateCount = 0;
        this.stats = {
            high24h: null,
            low24h: null,
            volume: 0
        };
        
        this.init();
    }

    init() {
        this.connectWebSocket();
        this.initChart();
        this.bindEvents();
        this.loadAlertsFromStorage();
        this.fetchInitialData();
    }

    connectWebSocket() {
        try {
            this.updateConnectionStatus('connecting');
            this.ws = new WebSocket('ws://localhost:8080');

            this.ws.onopen = () => {
                console.log('WebSocket connected');
                this.updateConnectionStatus('connected');
                this.reconnectAttempts = 0;
            };

            this.ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    this.handleWebSocketMessage(data);
                } catch (error) {
                    console.error('Error parsing WebSocket message:', error);
                }
            };

            this.ws.onclose = () => {
                console.log('WebSocket disconnected');
                this.updateConnectionStatus('disconnected');
                this.attemptReconnect();
            };

            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.updateConnectionStatus('disconnected');
            };

        } catch (error) {
            console.error('Error connecting to WebSocket:', error);
            this.updateConnectionStatus('disconnected');
            this.attemptReconnect();
        }
    }

    attemptReconnect() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            console.log(`Attempting reconnect ${this.reconnectAttempts}/${this.maxReconnectAttempts}...`);
            setTimeout(() => this.connectWebSocket(), this.reconnectInterval);
        } else {
            console.error('Max reconnection attempts reached');
            this.updateConnectionStatus('failed');
        }
    }

    handleWebSocketMessage(data) {
        switch (data.type) {
            case 'price_update':
                this.handlePriceUpdate(data.data);
                break;
            case 'price_history':
                this.handlePriceHistory(data.data);
                break;
            default:
                console.log('Unknown message type:', data.type);
        }
    }

    handlePriceUpdate(priceData) {
        // Update current price display
        this.updatePriceDisplay(priceData);
        
        // Add to price history
        this.priceHistory.push(priceData);
        if (this.priceHistory.length > 1000) {
            this.priceHistory.shift();
        }
        
        // Update statistics
        this.updateStats(priceData);
        
        // Update price history table
        this.updatePriceHistoryTable(priceData);
        
        // Update chart if visible
        if (this.chart && document.getElementById('chartSection').style.display !== 'none') {
            this.updateChart();
        }
        
        // Check alerts
        this.checkAlerts(priceData);
        
        // Update counter
        this.updateCount++;
        document.getElementById('updateCount').textContent = this.updateCount.toLocaleString();
    }

    handlePriceHistory(historyData) {
        this.priceHistory = historyData;
        this.populatePriceHistoryTable();
        if (this.chart) {
            this.updateChart();
        }
    }

    updatePriceDisplay(priceData) {
        const currentPriceEl = document.getElementById('currentPrice');
        const changeAmountEl = document.getElementById('changeAmount');
        const changePercentEl = document.getElementById('changePercent');
        const priceChangeEl = document.getElementById('priceChange');
        const confidenceEl = document.getElementById('confidence');
        const lastUpdateEl = document.getElementById('lastUpdate');
        
        // Update price with animation
        currentPriceEl.textContent = `$${priceData.price.toFixed(4)}`;
        currentPriceEl.classList.add('flash');
        setTimeout(() => currentPriceEl.classList.remove('flash'), 300);
        
        // Update change
        const changeAmount = priceData.change24h;
        const changePercent = priceData.changePercent;
        
        changeAmountEl.textContent = `${changeAmount >= 0 ? '+' : ''}$${changeAmount.toFixed(4)}`;
        changePercentEl.textContent = `(${changePercent >= 0 ? '+' : ''}${changePercent.toFixed(2)}%)`;
        
        // Update colors
        priceChangeEl.className = `price-change ${changeAmount >= 0 ? 'positive' : 'negative'}`;
        
        // Update metadata
        confidenceEl.textContent = `±$${priceData.confidence.toFixed(4)}`;
        lastUpdateEl.textContent = new Date(priceData.timestamp).toLocaleTimeString();
    }

    updateStats(priceData) {
        const price = priceData.price;
        
        // Update 24h high/low
        if (this.stats.high24h === null || price > this.stats.high24h) {
            this.stats.high24h = price;
            document.getElementById('high24h').textContent = `$${price.toFixed(4)}`;
        }
        
        if (this.stats.low24h === null || price < this.stats.low24h) {
            this.stats.low24h = price;
            document.getElementById('low24h').textContent = `$${price.toFixed(4)}`;
        }
        
        // Update volume (mock data for demo)
        this.stats.volume += Math.random() * 1000;
        document.getElementById('volume').textContent = this.stats.volume.toLocaleString(undefined, {
            maximumFractionDigits: 0
        });
    }

    updatePriceHistoryTable(priceData) {
        const tbody = document.getElementById('historyTableBody');
        const row = document.createElement('tr');
        row.className = 'new-row';
        
        const timeCell = document.createElement('td');
        timeCell.textContent = new Date(priceData.timestamp).toLocaleTimeString();
        
        const priceCell = document.createElement('td');
        priceCell.textContent = `$${priceData.price.toFixed(4)}`;
        
        const changeCell = document.createElement('td');
        const change = priceData.change24h;
        changeCell.textContent = `${change >= 0 ? '+' : ''}$${change.toFixed(4)}`;
        changeCell.className = change >= 0 ? 'price-positive' : 'price-negative';
        
        const confidenceCell = document.createElement('td');
        confidenceCell.textContent = `±$${priceData.confidence.toFixed(4)}`;
        
        row.appendChild(timeCell);
        row.appendChild(priceCell);
        row.appendChild(changeCell);
        row.appendChild(confidenceCell);
        
        // Add to top of table
        tbody.insertBefore(row, tbody.firstChild);
        
        // Keep only last 50 rows
        while (tbody.children.length > 50) {
            tbody.removeChild(tbody.lastChild);
        }
        
        // Remove animation class after animation completes
        setTimeout(() => row.classList.remove('new-row'), 300);
    }

    populatePriceHistoryTable() {
        const tbody = document.getElementById('historyTableBody');
        tbody.innerHTML = '';
        
        // Show last 50 prices
        const recentHistory = this.priceHistory.slice(-50).reverse();
        
        recentHistory.forEach(priceData => {
            const row = document.createElement('tr');
            
            const timeCell = document.createElement('td');
            timeCell.textContent = new Date(priceData.timestamp).toLocaleTimeString();
            
            const priceCell = document.createElement('td');
            priceCell.textContent = `$${priceData.price.toFixed(4)}`;
            
            const changeCell = document.createElement('td');
            const change = priceData.change24h;
            changeCell.textContent = `${change >= 0 ? '+' : ''}$${change.toFixed(4)}`;
            changeCell.className = change >= 0 ? 'price-positive' : 'price-negative';
            
            const confidenceCell = document.createElement('td');
            confidenceCell.textContent = `±$${priceData.confidence.toFixed(4)}`;
            
            row.appendChild(timeCell);
            row.appendChild(priceCell);
            row.appendChild(changeCell);
            row.appendChild(confidenceCell);
            
            tbody.appendChild(row);
        });
    }

    initChart() {
        const ctx = document.getElementById('priceChart').getContext('2d');
        
        this.chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'SOL/USD Price',
                    data: [],
                    borderColor: '#2563eb',
                    backgroundColor: 'rgba(37, 99, 235, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    intersect: false,
                    mode: 'index'
                },
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        backgroundColor: 'rgba(31, 32, 42, 0.95)',
                        titleColor: '#ffffff',
                        bodyColor: '#a0a1b8',
                        borderColor: '#3a3b4a',
                        borderWidth: 1
                    }
                },
                scales: {
                    x: {
                        type: 'time',
                        time: {
                            unit: 'minute',
                            displayFormats: {
                                minute: 'HH:mm'
                            }
                        },
                        grid: {
                            color: '#3a3b4a'
                        },
                        ticks: {
                            color: '#a0a1b8'
                        }
                    },
                    y: {
                        grid: {
                            color: '#3a3b4a'
                        },
                        ticks: {
                            color: '#a0a1b8',
                            callback: function(value) {
                                return '$' + value.toFixed(2);
                            }
                        }
                    }
                }
            }
        });
    }

    updateChart() {
        if (!this.chart || this.priceHistory.length === 0) return;
        
        const data = this.priceHistory.slice(-100); // Last 100 points
        const labels = data.map(item => new Date(item.timestamp));
        const prices = data.map(item => item.price);
        
        this.chart.data.labels = labels;
        this.chart.data.datasets[0].data = prices;
        this.chart.update('none');
    }

    updateConnectionStatus(status) {
        const statusIndicator = document.getElementById('statusIndicator');
        const statusText = document.getElementById('statusText');
        const statusDot = statusIndicator.querySelector('.status-dot');
        
        statusDot.className = `status-dot ${status}`;
        
        switch (status) {
            case 'connecting':
                statusText.textContent = 'Connecting...';
                break;
            case 'connected':
                statusText.textContent = 'Connected';
                break;
            case 'disconnected':
                statusText.textContent = 'Disconnected';
                break;
            case 'failed':
                statusText.textContent = 'Connection Failed';
                break;
        }
    }

    bindEvents() {
        // Chart toggle
        window.toggleChart = () => {
            const chartSection = document.getElementById('chartSection');
            const toggleText = document.getElementById('chartToggleText');
            
            if (chartSection.style.display === 'none') {
                chartSection.style.display = 'block';
                toggleText.textContent = 'Hide Chart';
                this.updateChart();
            } else {
                chartSection.style.display = 'none';
                toggleText.textContent = 'Show Chart';
            }
        };

        // Timeframe selector
        document.querySelectorAll('.timeframe-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.timeframe-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                this.currentTimeframe = btn.dataset.timeframe;
                this.updateChart();
            });
        });

        // Clear history
        window.clearHistory = () => {
            document.getElementById('historyTableBody').innerHTML = '';
            this.priceHistory = [];
        };

        // Alert modal functions
        window.showAddAlertModal = () => {
            const modal = document.getElementById('addAlertModal');
            const overlay = document.getElementById('overlay');
            modal.classList.add('show');
            overlay.style.display = 'block';
            // Focus trap for accessibility
            const firstInput = modal.querySelector('input, select, button');
            if (firstInput) firstInput.focus();
        };

        window.hideAddAlertModal = () => {
            const modal = document.getElementById('addAlertModal');
            const overlay = document.getElementById('overlay');
            modal.classList.remove('show');
            overlay.style.display = 'none';
            // Clear any form data
            const form = document.getElementById('alertForm');
            if (form) form.reset();
        };

        // Add escape key handler for modal
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                const modal = document.getElementById('addAlertModal');
                if (modal && modal.classList.contains('show')) {
                    hideAddAlertModal();
                }
            }
        });

        // Ensure overlay click works properly
        document.getElementById('overlay').addEventListener('click', (e) => {
            // Make sure we only close when clicking the overlay itself, not its children
            if (e.target === e.currentTarget) {
                hideAddAlertModal();
            }
        });

        // Alert form submission
        document.getElementById('alertForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.addAlert();
        });
    }

    addAlert() {
        const alertType = document.getElementById('alertType').value;
        const alertPrice = parseFloat(document.getElementById('alertPrice').value);
        
        if (isNaN(alertPrice) || alertPrice <= 0) {
            alert('Please enter a valid price');
            return;
        }

        const alert = {
            id: Date.now(),
            type: alertType,
            price: alertPrice,
            triggered: false
        };

        this.alerts.push(alert);
        this.saveAlertsToStorage();
        this.renderAlerts();
        
        // Close modal (form reset is handled in hideAddAlertModal)
        hideAddAlertModal();
    }

    removeAlert(alertId) {
        this.alerts = this.alerts.filter(alert => alert.id !== alertId);
        this.saveAlertsToStorage();
        this.renderAlerts();
    }

    checkAlerts(priceData) {
        const currentPrice = priceData.price;
        
        this.alerts.forEach(alert => {
            if (alert.triggered) return;
            
            let shouldTrigger = false;
            
            if (alert.type === 'above' && currentPrice >= alert.price) {
                shouldTrigger = true;
            } else if (alert.type === 'below' && currentPrice <= alert.price) {
                shouldTrigger = true;
            }
            
            if (shouldTrigger) {
                alert.triggered = true;
                this.showAlertNotification(alert, currentPrice);
            }
        });
        
        this.renderAlerts();
        this.saveAlertsToStorage();
    }

    showAlertNotification(alert, currentPrice) {
        const message = `SOL/USD ${alert.type} $${alert.price}: Current price $${currentPrice.toFixed(4)}`;
        
        // Show browser notification if supported
        if ('Notification' in window && Notification.permission === 'granted') {
            new Notification('Price Alert', { body: message });
        } else {
            // Fallback to alert
            alert(message);
        }
    }

    renderAlerts() {
        const container = document.getElementById('alertsContainer');
        
        if (this.alerts.length === 0) {
            container.innerHTML = '<div class="no-alerts">No active alerts</div>';
            return;
        }
        
        container.innerHTML = this.alerts.map(alert => `
            <div class="alert-item ${alert.triggered ? 'triggered' : ''}">
                <div class="alert-info">
                    <div class="alert-type">
                        Price ${alert.type} $${alert.price.toFixed(4)}
                    </div>
                    <div class="alert-price">
                        ${alert.triggered ? 'Triggered' : 'Active'}
                    </div>
                </div>
                <button class="alert-remove" onclick="app.removeAlert(${alert.id})">
                    Remove
                </button>
            </div>
        `).join('');
    }

    saveAlertsToStorage() {
        localStorage.setItem('solPriceAlerts', JSON.stringify(this.alerts));
    }

    loadAlertsFromStorage() {
        const stored = localStorage.getItem('solPriceAlerts');
        if (stored) {
            try {
                this.alerts = JSON.parse(stored);
                this.renderAlerts();
            } catch (e) {
                console.error('Error loading alerts from storage:', e);
            }
        }
    }

    async fetchInitialData() {
        try {
            // Fetch latest price
            const priceResponse = await fetch('http://localhost:3000/api/price/latest');
            if (priceResponse.ok) {
                const priceData = await priceResponse.json();
                this.handlePriceUpdate(priceData);
            }

            // Fetch price history
            const historyResponse = await fetch('http://localhost:3000/api/price/history?limit=100');
            if (historyResponse.ok) {
                const historyData = await historyResponse.json();
                this.handlePriceHistory(historyData);
            }

            // Fetch stats
            const statsResponse = await fetch('http://localhost:3000/api/stats');
            if (statsResponse.ok) {
                const stats = await statsResponse.json();
                document.getElementById('connectedClients').textContent = stats.connectedClients;
            }
        } catch (error) {
            console.error('Error fetching initial data:', error);
        }
    }
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.app = new PriceStreamApp();
    
    // Request notification permission
    if ('Notification' in window && Notification.permission === 'default') {
        Notification.requestPermission();
    }
});

// Update stats periodically
setInterval(async () => {
    try {
        const response = await fetch('http://localhost:3000/api/stats');
        if (response.ok) {
            const stats = await response.json();
            document.getElementById('connectedClients').textContent = stats.connectedClients;
        }
    } catch (error) {
        // Ignore errors for periodic updates
    }
}, 30000); // Every 30 seconds