// Futuristic Interactive Features for Literary Analyst Agent
class FuturisticUI {
    constructor() {
        this.init();
    }

    init() {
        this.createMatrixEffect();
        this.createDataStream();
        this.initThemeToggle();
        this.initVoiceCommands();
        this.initProgressiveWebApp();
        this.initAdvancedAnimations();
        this.initParallaxEffects();
        this.initTypingEffect();
        this.initPerformanceOptimizations();
    }

    // Matrix Digital Rain Effect
    createMatrixEffect() {
        if (window.innerWidth < 768) return; // Skip on mobile for performance

        const matrixContainer = document.createElement('div');
        matrixContainer.className = 'matrix-bg';
        document.body.appendChild(matrixContainer);

        const chars = '01アカサタナハマヤラワガザダバパイキシチニヒミリギジヂビピウクスツヌフムユルグズヅブプエケセテネヘメレゲゼデベペオコソトノホモヨロゴゾドボポヲン';
        
        for (let i = 0; i < 15; i++) {
            setTimeout(() => {
                this.createMatrixColumn(matrixContainer, chars);
            }, i * 500);
        }
    }

    createMatrixColumn(container, chars) {
        const column = document.createElement('div');
        column.style.cssText = `
            position: absolute;
            left: ${Math.random() * 100}%;
            width: 20px;
            height: 100vh;
            overflow: hidden;
        `;

        for (let i = 0; i < 20; i++) {
            const char = document.createElement('div');
            char.className = 'matrix-char';
            char.textContent = chars[Math.floor(Math.random() * chars.length)];
            char.style.top = (i * 20) + 'px';
            char.style.animationDelay = Math.random() * 8 + 's';
            column.appendChild(char);
        }

        container.appendChild(column);
    }

    // Data Stream Effect
    createDataStream() {
        if (window.innerWidth < 1200) return; // Skip on smaller screens

        const dataStream = document.createElement('div');
        dataStream.className = 'data-stream';
        document.body.appendChild(dataStream);

        setInterval(() => {
            const flow = document.createElement('div');
            flow.className = 'data-flow';
            flow.style.animationDelay = Math.random() * 2 + 's';
            flow.style.right = Math.random() * 200 + 'px';
            dataStream.appendChild(flow);

            setTimeout(() => {
                if (flow.parentNode) {
                    flow.parentNode.removeChild(flow);
                }
            }, 3000);
        }, 800);
    }

    // Theme Toggle
    initThemeToggle() {
        const themeToggle = document.createElement('button');
        themeToggle.className = 'theme-toggle';
        themeToggle.innerHTML = '<i class="fas fa-palette"></i>';
        themeToggle.setAttribute('aria-label', 'Toggle Theme');
        
        let currentTheme = 0;
        const themes = [
            { name: 'cyber-blue', primary: '#00d4ff', secondary: '#b794f6' },
            { name: 'neon-green', primary: '#48bb78', secondary: '#68d391' },
            { name: 'plasma-purple', primary: '#b794f6', secondary: '#d6bcfa' },
            { name: 'fire-orange', primary: '#ff6b35', secondary: '#ffa726' }
        ];

        themeToggle.addEventListener('click', () => {
            currentTheme = (currentTheme + 1) % themes.length;
            const theme = themes[currentTheme];
            
            document.documentElement.style.setProperty('--neon-blue', theme.primary);
            document.documentElement.style.setProperty('--neon-purple', theme.secondary);
            
            // Add animation
            themeToggle.style.transform = 'scale(1.2) rotate(180deg)';
            setTimeout(() => {
                themeToggle.style.transform = '';
            }, 300);
        });

        document.body.appendChild(themeToggle);
    }

    // Voice Commands (Web Speech API)
    initVoiceCommands() {
        if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
            return;
        }

        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        const recognition = new SpeechRecognition();
        
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.lang = 'en-US';

        const voiceButton = document.createElement('button');
        voiceButton.className = 'voice-control';
        voiceButton.innerHTML = '<i class="fas fa-microphone"></i>';
        voiceButton.style.cssText = `
            position: fixed;
            bottom: 2rem;
            right: 2rem;
            z-index: 1000;
            background: var(--glass-bg);
            border: 1px solid var(--glass-border);
            border-radius: 50%;
            width: 60px;
            height: 60px;
            color: var(--neon-blue);
            backdrop-filter: blur(10px);
            cursor: pointer;
            transition: all 0.3s ease;
        `;

        voiceButton.addEventListener('click', () => {
            recognition.start();
            voiceButton.innerHTML = '<i class="fas fa-stop-circle"></i>';
            voiceButton.style.background = 'rgba(255, 0, 0, 0.2)';
        });

        recognition.onresult = (event) => {
            const command = event.results[0][0].transcript.toLowerCase();
            this.processVoiceCommand(command);
            voiceButton.innerHTML = '<i class="fas fa-microphone"></i>';
            voiceButton.style.background = 'var(--glass-bg)';
        };

        recognition.onerror = () => {
            voiceButton.innerHTML = '<i class="fas fa-microphone"></i>';
            voiceButton.style.background = 'var(--glass-bg)';
        };

        document.body.appendChild(voiceButton);
    }

    processVoiceCommand(command) {
        if (command.includes('analyze') || command.includes('start analysis')) {
            const analyzeButton = document.querySelector('button[type="submit"]');
            if (analyzeButton) {
                analyzeButton.click();
                this.showNotification('Analysis started!', 'success');
            }
        } else if (command.includes('upload') || command.includes('file')) {
            const fileInput = document.querySelector('input[type="file"]');
            if (fileInput) {
                fileInput.click();
                this.showNotification('File upload dialog opened!', 'info');
            }
        } else if (command.includes('home') || command.includes('main page')) {
            window.location.href = '/';
        } else if (command.includes('sample') || command.includes('demo')) {
            window.location.href = '/sample';
        } else {
            this.showNotification('Command not recognized. Try "analyze", "upload", or "home".', 'warning');
        }
    }

    // Progressive Web App Features
    initProgressiveWebApp() {
        // Service Worker Registration
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.register('/sw.js').catch(() => {
                console.log('Service Worker registration failed');
            });
        }

        // Install App Banner
        let deferredPrompt;
        window.addEventListener('beforeinstallprompt', (e) => {
            e.preventDefault();
            deferredPrompt = e;
            this.showInstallBanner();
        });
    }

    showInstallBanner() {
        const banner = document.createElement('div');
        banner.className = 'install-banner glass-card';
        banner.style.cssText = `
            position: fixed;
            top: 1rem;
            left: 50%;
            transform: translateX(-50%);
            z-index: 9999;
            padding: 1rem 2rem;
            border-radius: 50px;
            display: flex;
            align-items: center;
            gap: 1rem;
            animation: slideDown 0.5s ease;
        `;

        banner.innerHTML = `
            <i class="fas fa-download"></i>
            <span>Install Literary Analyst as an app</span>
            <button class="btn btn-sm btn-outline-light" onclick="this.parentElement.style.display='none'">
                Maybe Later
            </button>
            <button class="btn btn-sm btn-light text-dark" id="installApp">
                Install
            </button>
        `;

        document.body.appendChild(banner);

        document.getElementById('installApp').addEventListener('click', () => {
            if (deferredPrompt) {
                deferredPrompt.prompt();
                deferredPrompt.userChoice.then(() => {
                    deferredPrompt = null;
                    banner.remove();
                });
            }
        });

        setTimeout(() => {
            if (banner.parentNode) {
                banner.remove();
            }
        }, 10000);
    }

    // Advanced Animations
    initAdvancedAnimations() {
        // Intersection Observer for scroll animations
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('animate-in');
                    if (entry.target.classList.contains('counter')) {
                        this.animateCounter(entry.target);
                    }
                }
            });
        }, { threshold: 0.1 });

        document.querySelectorAll('.glass-card, .metric-card').forEach(el => {
            el.style.opacity = '0';
            el.style.transform = 'translateY(50px)';
            el.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
            observer.observe(el);
        });

        // Add animate-in styles
        const style = document.createElement('style');
        style.textContent = `
            .animate-in {
                opacity: 1 !important;
                transform: translateY(0) !important;
            }
        `;
        document.head.appendChild(style);
    }

    // Parallax Effects
    initParallaxEffects() {
        if (window.innerWidth < 768) return; // Skip on mobile

        window.addEventListener('scroll', () => {
            const scrolled = window.pageYOffset;
            const parallax = document.querySelectorAll('.parallax');
            
            parallax.forEach(element => {
                const speed = element.dataset.speed || 0.5;
                element.style.transform = `translateY(${scrolled * speed}px)`;
            });
        });
    }

    // Typing Effect
    initTypingEffect() {
        const typeElements = document.querySelectorAll('[data-type]');
        
        typeElements.forEach(element => {
            const text = element.dataset.type;
            element.textContent = '';
            
            let i = 0;
            const typeInterval = setInterval(() => {
                element.textContent += text.charAt(i);
                i++;
                if (i > text.length) {
                    clearInterval(typeInterval);
                }
            }, 100);
        });
    }

    // Performance Optimizations
    initPerformanceOptimizations() {
        // Lazy loading for images
        if ('IntersectionObserver' in window) {
            const imageObserver = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        const img = entry.target;
                        img.src = img.dataset.src;
                        img.classList.remove('lazy');
                        imageObserver.unobserve(img);
                    }
                });
            });

            document.querySelectorAll('img[data-src]').forEach(img => {
                imageObserver.observe(img);
            });
        }

        // Debounced resize handler
        let resizeTimeout;
        window.addEventListener('resize', () => {
            clearTimeout(resizeTimeout);
            resizeTimeout = setTimeout(() => {
                this.handleResize();
            }, 250);
        });
    }

    handleResize() {
        // Cleanup animations on mobile
        if (window.innerWidth < 768) {
            const matrixBg = document.querySelector('.matrix-bg');
            const dataStream = document.querySelector('.data-stream');
            
            if (matrixBg) matrixBg.style.display = 'none';
            if (dataStream) dataStream.style.display = 'none';
        }
    }

    // Counter Animation
    animateCounter(element) {
        const target = parseInt(element.textContent.replace(/,/g, ''));
        const duration = 2000;
        const step = target / (duration / 16);
        let current = 0;

        const timer = setInterval(() => {
            current += step;
            if (current >= target) {
                current = target;
                clearInterval(timer);
            }
            element.textContent = Math.floor(current).toLocaleString();
        }, 16);
    }

    // Notification System
    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.style.cssText = `
            position: fixed;
            top: 2rem;
            right: 2rem;
            z-index: 10000;
            background: var(--glass-bg);
            border: 1px solid var(--glass-border);
            border-radius: 10px;
            padding: 1rem 1.5rem;
            backdrop-filter: blur(10px);
            color: white;
            max-width: 300px;
            animation: slideInRight 0.3s ease;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        `;

        const icon = {
            success: 'fas fa-check-circle',
            warning: 'fas fa-exclamation-triangle',
            error: 'fas fa-times-circle',
            info: 'fas fa-info-circle'
        }[type];

        notification.innerHTML = `
            <div class="d-flex align-items-center">
                <i class="${icon} me-2"></i>
                <span>${message}</span>
                <button class="btn btn-sm ms-auto" onclick="this.parentElement.parentElement.remove()">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        `;

        document.body.appendChild(notification);

        setTimeout(() => {
            if (notification.parentNode) {
                notification.style.animation = 'slideOutRight 0.3s ease';
                setTimeout(() => notification.remove(), 300);
            }
        }, 5000);
    }

    // Audio Feedback
    playSound(type) {
        if (!window.AudioContext && !window.webkitAudioContext) return;

        const audioContext = new (window.AudioContext || window.webkitAudioContext)();
        const oscillator = audioContext.createOscillator();
        const gainNode = audioContext.createGain();

        oscillator.connect(gainNode);
        gainNode.connect(audioContext.destination);

        const frequencies = {
            success: 800,
            error: 200,
            click: 1000,
            notification: 600
        };

        oscillator.frequency.setValueAtTime(frequencies[type] || 400, audioContext.currentTime);
        oscillator.type = 'sine';

        gainNode.gain.setValueAtTime(0.1, audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.2);

        oscillator.start(audioContext.currentTime);
        oscillator.stop(audioContext.currentTime + 0.2);
    }
}

// Additional CSS animations
const additionalStyles = `
@keyframes slideDown {
    from { transform: translateX(-50%) translateY(-100%); }
    to { transform: translateX(-50%) translateY(0); }
}

@keyframes slideInRight {
    from { transform: translateX(100%); }
    to { transform: translateX(0); }
}

@keyframes slideOutRight {
    from { transform: translateX(0); }
    to { transform: translateX(100%); }
}

.voice-control:hover {
    transform: scale(1.1);
    box-shadow: 0 0 20px var(--neon-blue);
}

.install-banner {
    animation: slideDown 0.5s ease;
}
`;

// Add styles to document
const styleSheet = document.createElement('style');
styleSheet.textContent = additionalStyles;
document.head.appendChild(styleSheet);

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    new FuturisticUI();
});

// Export for use in other files
window.FuturisticUI = FuturisticUI;
