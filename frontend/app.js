class Live2DEmotionApp {
    constructor() {
        this.ws = null;
        this.wsUrl = 'ws://localhost:8765/ws';
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 10;
        this.reconnectDelay = 1000;
        this.history = [];
        
        this.heartbeatInterval = 5000;
        this.heartbeatTimer = null;
        this.pingTimeout = 3000;
        this.pingTimeoutTimer = null;
        this.missedPongs = 0;
        this.maxMissedPongs = 3;
        this.isReconnecting = false;
        this.isDestroying = false;
        
        this.init();
    }

    init() {
        this.connectWebSocket();
        this.bindEvents();
        this.startIdleAnimation();
    }

    connectWebSocket() {
        if (this.isDestroying) return;
        
        try {
            this.ws = new WebSocket(this.wsUrl);
            
            this.ws.onopen = () => {
                console.log('WebSocket connected');
                this.updateConnectionStatus(true);
                this.reconnectAttempts = 0;
                this.missedPongs = 0;
                this.isReconnecting = false;
                this.startHeartbeat();
            };

            this.ws.onmessage = (event) => {
                const startTime = performance.now();
                const data = JSON.parse(event.data);
                
                if (data.type === 'pong') {
                    this.handlePong(data);
                    return;
                }
                
                this.handleEmotionResult(data, startTime);
            };

            this.ws.onclose = (event) => {
                console.log('WebSocket disconnected, code:', event.code, 'reason:', event.reason);
                this.stopHeartbeat();
                this.updateConnectionStatus(false);
                this.resetToNeutralExpression();
                
                if (!this.isDestroying && !this.isReconnecting) {
                    this.attemptReconnect();
                }
            };

            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.updateConnectionStatus(false);
            };

        } catch (error) {
            console.error('Failed to connect WebSocket:', error);
            this.updateConnectionStatus(false);
            this.attemptReconnect();
        }
    }

    attemptReconnect() {
        if (this.isReconnecting) return;
        
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            this.isReconnecting = true;
            console.log(`Reconnecting... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
            setTimeout(() => {
                this.connectWebSocket();
            }, this.reconnectDelay * this.reconnectAttempts);
        } else {
            console.error('Max reconnection attempts reached');
            this.isReconnecting = false;
        }
    }

    startHeartbeat() {
        this.stopHeartbeat();
        console.log('Starting heartbeat (every ' + this.heartbeatInterval + 'ms)');
        
        this.heartbeatTimer = setInterval(() => {
            this.sendPing();
        }, this.heartbeatInterval);
    }

    stopHeartbeat() {
        if (this.heartbeatTimer) {
            clearInterval(this.heartbeatTimer);
            this.heartbeatTimer = null;
        }
        if (this.pingTimeoutTimer) {
            clearTimeout(this.pingTimeoutTimer);
            this.pingTimeoutTimer = null;
        }
    }

    sendPing() {
        if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
            this.handleMissedPong();
            return;
        }

        try {
            const pingMessage = JSON.stringify({
                type: 'ping',
                timestamp: Date.now()
            });
            this.ws.send(pingMessage);
            console.debug('Ping sent');

            if (this.pingTimeoutTimer) {
                clearTimeout(this.pingTimeoutTimer);
            }

            this.pingTimeoutTimer = setTimeout(() => {
                this.handleMissedPong();
            }, this.pingTimeout);

        } catch (error) {
            console.error('Failed to send ping:', error);
            this.handleMissedPong();
        }
    }

    handlePong(data) {
        this.missedPongs = 0;
        
        if (this.pingTimeoutTimer) {
            clearTimeout(this.pingTimeoutTimer);
            this.pingTimeoutTimer = null;
        }

        const latency = Date.now() - data.timestamp;
        console.debug(`Pong received, latency: ${latency}ms`);
        
        document.getElementById('latency').textContent = `${latency}ms`;
    }

    handleMissedPong() {
        this.missedPongs++;
        console.warn(`Missed pong ${this.missedPongs}/${this.maxMissedPongs}`);

        if (this.missedPongs >= this.maxMissedPongs) {
            console.error('Too many missed pongs, reconnecting...');
            this.destroyAndReconnect();
        }
    }

    destroyAndReconnect() {
        if (this.isDestroying || this.isReconnecting) return;
        
        this.isDestroying = true;
        console.log('Destroying old WebSocket connection');

        this.stopHeartbeat();
        this.resetToNeutralExpression();

        if (this.ws) {
            try {
                this.ws.onclose = () => {};
                this.ws.onerror = () => {};
                this.ws.onmessage = () => {};
                this.ws.close(1000, 'Heartbeat timeout');
            } catch (e) {
                console.error('Error closing WebSocket:', e);
            }
            this.ws = null;
        }

        this.updateConnectionStatus(false);

        setTimeout(() => {
            this.isDestroying = false;
            this.missedPongs = 0;
            this.reconnectAttempts = 0;
            this.connectWebSocket();
        }, 500);
    }

    resetToNeutralExpression() {
        console.log('Resetting to neutral expression');
        
        const avatar = document.getElementById('avatarFace');
        const status = document.getElementById('currentStatus');
        const emotionIcon = document.getElementById('emotionIcon');
        const emotionName = document.getElementById('emotionName');
        const emotionConfidence = document.getElementById('emotionConfidence');
        const emotionBar = document.getElementById('emotionBar');
        const bubble = document.getElementById('speechBubble');
        const smoothBadge = document.getElementById('smoothBadge');
        const rawComparison = document.getElementById('rawComparison');

        if (avatar) {
            avatar.classList.remove('happy', 'sad', 'surprised', 'blink');
            void avatar.offsetWidth;
            avatar.textContent = '😊';
        }
        
        if (status) {
            status.textContent = '重新连接中...';
        }

        if (emotionIcon) {
            emotionIcon.textContent = '🤔';
        }
        if (emotionName) {
            emotionName.textContent = '等待分析...';
        }
        if (emotionConfidence) {
            emotionConfidence.textContent = '置信度: --%';
        }
        if (emotionBar) {
            emotionBar.style.width = '0%';
        }
        if (bubble) {
            bubble.classList.remove('show');
        }
        if (smoothBadge) {
            smoothBadge.textContent = '平滑中';
            smoothBadge.classList.remove('off');
        }
        if (rawComparison) {
            rawComparison.style.display = 'none';
        }

        const probBars = ['probPositive', 'probNegative', 'probSurprise'];
        const probTexts = ['probPositiveText', 'probNegativeText', 'probSurpriseText'];
        probBars.forEach(id => {
            const el = document.getElementById(id);
            if (el) el.style.width = '0%';
        });
        probTexts.forEach(id => {
            const el = document.getElementById(id);
            if (el) el.textContent = '0%';
        });

        if (window.live2dController) {
            window.live2dController.resetToNeutral();
        }
    }

    updateConnectionStatus(connected) {
        const statusDot = document.getElementById('wsStatus');
        const statusText = document.getElementById('wsStatusText');
        
        if (connected) {
            statusDot.className = 'status-dot connected';
            statusText.textContent = '已连接';
        } else {
            statusDot.className = 'status-dot disconnected';
            statusText.textContent = '断开连接';
        }
    }

    bindEvents() {
        const sendBtn = document.getElementById('sendBtn');
        const input = document.getElementById('danmakuInput');
        
        sendBtn.addEventListener('click', () => this.sendDanmaku());
        
        input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.sendDanmaku();
            }
        });

        const quickBtns = document.querySelectorAll('.quick-btn');
        quickBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                const text = btn.dataset.text;
                input.value = text;
                this.sendDanmaku();
            });
        });
    }

    sendDanmaku() {
        const input = document.getElementById('danmakuInput');
        const text = input.value.trim();
        
        if (!text) return;
        if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
            alert('WebSocket未连接，请稍后重试');
            return;
        }

        const message = JSON.stringify({ text: text });
        this.ws.send(message);
        
        input.value = '';
    }

    handleEmotionResult(data, startTime) {
        const endTime = performance.now();
        const totalLatency = Math.round(endTime - startTime + data.processing_time);
        
        this.updateEmotionDisplay(data);
        this.updateProbabilityDistribution(data.prob_distribution);
        this.updateSmoothStatus(data.smoothed);
        this.updateRawComparison(data);
        this.updateCharacterExpression(data.emotion, data.confidence);
        this.addToHistory(data);
        this.showSpeechBubble(data.original_text, data.emotion);
        
        document.getElementById('latency').textContent = `${totalLatency}ms`;
        document.getElementById('latencyInfo').style.display = 'block';
        document.getElementById('processingTime').textContent = data.processing_time.toFixed(1);
    }

    updateEmotionDisplay(data) {
        const emotionMap = {
            positive: { icon: '😄', name: '积极', color: '#4CAF50' },
            negative: { icon: '😢', name: '消极', color: '#f44336' },
            surprise: { icon: '😲', name: '惊讶', color: '#ff9800' }
        };

        const emotion = emotionMap[data.emotion] || emotionMap.positive;
        
        document.getElementById('emotionIcon').textContent = emotion.icon;
        document.getElementById('emotionName').textContent = emotion.name;
        document.getElementById('emotionConfidence').textContent = `置信度: ${(data.confidence * 100).toFixed(1)}%`;
        document.getElementById('emotionBar').style.width = `${data.confidence * 100}%`;
    }

    updateProbabilityDistribution(probDist) {
        if (!probDist) return;
        
        document.getElementById('probPositive').style.width = `${(probDist.positive * 100).toFixed(1)}%`;
        document.getElementById('probPositiveText').textContent = `${(probDist.positive * 100).toFixed(1)}%`;
        
        document.getElementById('probNegative').style.width = `${(probDist.negative * 100).toFixed(1)}%`;
        document.getElementById('probNegativeText').textContent = `${(probDist.negative * 100).toFixed(1)}%`;
        
        document.getElementById('probSurprise').style.width = `${(probDist.surprise * 100).toFixed(1)}%`;
        document.getElementById('probSurpriseText').textContent = `${(probDist.surprise * 100).toFixed(1)}%`;
    }

    updateSmoothStatus(smoothed) {
        const badge = document.getElementById('smoothBadge');
        if (smoothed) {
            badge.textContent = '平滑中';
            badge.classList.remove('off');
        } else {
            badge.textContent = '原始';
            badge.classList.add('off');
        }
    }

    updateRawComparison(data) {
        const comparisonDiv = document.getElementById('rawComparison');
        
        if (data.smoothed && data.raw_emotion) {
            const emotionMap = {
                positive: '积极',
                negative: '消极',
                surprise: '惊讶'
            };
            
            document.getElementById('rawEmotionText').textContent = 
                emotionMap[data.raw_emotion] || data.raw_emotion;
            document.getElementById('rawConfidenceText').textContent = 
                `(${(data.raw_confidence * 100).toFixed(1)}%)`;
            comparisonDiv.style.display = 'block';
        } else {
            comparisonDiv.style.display = 'none';
        }
    }

    updateCharacterExpression(emotion, confidence) {
        const avatar = document.getElementById('avatarFace');
        const status = document.getElementById('currentStatus');
        
        avatar.classList.remove('happy', 'sad', 'surprised', 'blink');
        
        const expressionMap = {
            positive: { face: '😄', status: '开心', animClass: 'happy' },
            negative: { face: '😢', status: '难过', animClass: 'sad' },
            surprise: { face: '😲', status: '惊讶', animClass: 'surprised' }
        };

        const expr = expressionMap[emotion] || expressionMap.positive;
        
        avatar.textContent = expr.face;
        status.textContent = expr.status;
        
        void avatar.offsetWidth;
        avatar.classList.add(expr.animClass);
        
        const blinkInterval = setInterval(() => {
            avatar.classList.add('blink');
            setTimeout(() => avatar.classList.remove('blink'), 200);
        }, 3000);

        setTimeout(() => {
            clearInterval(blinkInterval);
        }, 10000);
    }

    showSpeechBubble(text, emotion) {
        const bubble = document.getElementById('speechBubble');
        const responses = {
            positive: ['哇！谢谢你的支持~', '好开心呀！', '么么哒~', '你真有眼光！'],
            negative: ['别这样嘛...', '呜呜呜...', '我会努力的！', '请给我一点鼓励吧~'],
            surprise: ['真的吗？！', '太惊讶了！', '哇塞！', '这是真的假的？']
        };

        const responseList = responses[emotion] || responses.positive;
        const response = responseList[Math.floor(Math.random() * responseList.length)];
        
        bubble.textContent = response;
        bubble.classList.add('show');
        
        setTimeout(() => {
            bubble.classList.remove('show');
        }, 3000);
    }

    addToHistory(data) {
        this.history.unshift(data);
        if (this.history.length > 10) {
            this.history.pop();
        }
        this.renderHistory();
    }

    renderHistory() {
        const container = document.getElementById('historyList');
        container.innerHTML = this.history.map(item => `
            <div class="history-item">
                <div class="history-text">${this.escapeHtml(item.original_text)}</div>
                <span class="history-emotion ${item.emotion}">${item.emotion}</span>
                <span style="color: #888; margin-left: 8px;">${(item.confidence * 100).toFixed(0)}%</span>
            </div>
        `).join('');
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    startIdleAnimation() {
        setInterval(() => {
            const avatar = document.getElementById('avatarFace');
            if (!avatar.classList.contains('happy') && 
                !avatar.classList.contains('sad') && 
                !avatar.classList.contains('surprised')) {
                avatar.classList.add('blink');
                setTimeout(() => avatar.classList.remove('blink'), 200);
            }
        }, 4000);
    }
}

class Live2DModelController {
    constructor() {
        this.currentExpression = 'neutral';
        this.currentMotion = 'idle';
    }

    setExpression(emotion, confidence) {
        const expressionMap = {
            positive: 'happy',
            negative: 'sad',
            surprise: 'surprised'
        };
        
        this.currentExpression = expressionMap[emotion] || 'neutral';
        console.log(`Live2D Expression: ${this.currentExpression} (confidence: ${confidence})`);
        this.applyLive2DParams(emotion, confidence);
    }

    applyLive2DParams(emotion, confidence) {
        const params = {
            positive: {
                'ParamEyeOpen': 1.0,
                'ParamMouthOpenY': 0.3 + confidence * 0.4,
                'ParamMouthForm': 1.0,
                'ParamBrowLY': 0.5,
                'ParamBrowRY': 0.5,
                'ParamAngleX': Math.sin(Date.now() / 500) * 5,
                'ParamBodyAngleX': Math.sin(Date.now() / 700) * 3
            },
            negative: {
                'ParamEyeOpen': 0.6,
                'ParamMouthOpenY': 0.1,
                'ParamMouthForm': -1.0,
                'ParamBrowLY': -0.5,
                'ParamBrowRY': -0.5,
                'ParamAngleX': 0,
                'ParamBodyAngleX': -5
            },
            surprise: {
                'ParamEyeOpen': 1.2,
                'ParamMouthOpenY': 0.8 + confidence * 0.2,
                'ParamMouthForm': 0,
                'ParamBrowLY': 1.0,
                'ParamBrowRY': 1.0,
                'ParamAngleX': Math.sin(Date.now() / 200) * 10,
                'ParamBodyAngleX': Math.sin(Date.now() / 300) * 8
            }
        };

        console.log('Live2D Parameters:', params[emotion] || params.positive);
    }

    triggerMotion(motionType) {
        this.currentMotion = motionType;
        console.log(`Live2D Motion: ${motionType}`);
    }

    resetToNeutral() {
        this.currentExpression = 'neutral';
        this.currentMotion = 'idle';
        console.log('Live2D reset to neutral expression');
        
        const neutralParams = {
            'ParamEyeOpen': 1.0,
            'ParamMouthOpenY': 0.0,
            'ParamMouthForm': 0.0,
            'ParamBrowLY': 0.0,
            'ParamBrowRY': 0.0,
            'ParamAngleX': 0.0,
            'ParamAngleY': 0.0,
            'ParamAngleZ': 0.0,
            'ParamBodyAngleX': 0.0,
            'ParamBodyAngleY': 0.0,
            'ParamBodyAngleZ': 0.0,
            'ParamBreath': 0.5
        };
        
        console.log('Live2D Neutral Parameters:', neutralParams);
        return neutralParams;
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.app = new Live2DEmotionApp();
    window.live2dController = new Live2DModelController();
    console.log('Live2D Emotion App initialized');
});