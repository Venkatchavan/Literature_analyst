// Service Worker for Literary Analyst Agent PWA
const CACHE_NAME = 'literary-analyst-v2.0.0';
const STATIC_CACHE = 'static-v2.0.0';
const API_CACHE = 'api-v2.0.0';

// Files to cache for offline functionality
const STATIC_FILES = [
    '/',
    '/static/css/futuristic.css',
    '/static/js/futuristic.js',
    '/manifest.json',
    'https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css',
    'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css',
    'https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Exo+2:wght@300;400;500;600;700&display=swap',
    'https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js',
    'https://cdn.jsdelivr.net/npm/chart.js'
];

// API endpoints to cache
const API_ENDPOINTS = [
    '/api/status',
    '/api/health',
    '/api/capabilities'
];

// Install event - cache static files
self.addEventListener('install', event => {
    console.log('Service Worker: Installing...');
    
    event.waitUntil(
        Promise.all([
            caches.open(STATIC_CACHE).then(cache => {
                console.log('Service Worker: Caching static files');
                return cache.addAll(STATIC_FILES);
            }),
            caches.open(API_CACHE).then(cache => {
                console.log('Service Worker: Pre-caching API endpoints');
                return Promise.all(
                    API_ENDPOINTS.map(endpoint => {
                        return fetch(endpoint)
                            .then(response => cache.put(endpoint, response.clone()))
                            .catch(err => console.log(`Failed to cache ${endpoint}:`, err));
                    })
                );
            })
        ]).then(() => {
            console.log('Service Worker: Installation complete');
            self.skipWaiting();
        })
    );
});

// Activate event - cleanup old caches
self.addEventListener('activate', event => {
    console.log('Service Worker: Activating...');
    
    event.waitUntil(
        caches.keys().then(cacheNames => {
            return Promise.all(
                cacheNames.map(cacheName => {
                    if (cacheName !== STATIC_CACHE && cacheName !== API_CACHE) {
                        console.log('Service Worker: Deleting old cache:', cacheName);
                        return caches.delete(cacheName);
                    }
                })
            );
        }).then(() => {
            console.log('Service Worker: Activation complete');
            return self.clients.claim();
        })
    );
});

// Fetch event - serve from cache or network
self.addEventListener('fetch', event => {
    const { request } = event;
    const url = new URL(request.url);

    // Handle different types of requests
    if (request.method === 'GET') {
        if (isStaticFile(request.url)) {
            event.respondWith(cacheFirstStrategy(request, STATIC_CACHE));
        } else if (isAPIRequest(request.url)) {
            event.respondWith(networkFirstStrategy(request, API_CACHE));
        } else if (isHTMLRequest(request)) {
            event.respondWith(networkFirstWithFallback(request));
        } else {
            event.respondWith(networkFirstStrategy(request, STATIC_CACHE));
        }
    } else if (request.method === 'POST') {
        // Handle POST requests (like analysis submissions)
        event.respondWith(handlePostRequest(request));
    }
});

// Cache-first strategy for static files
async function cacheFirstStrategy(request, cacheName) {
    try {
        const cache = await caches.open(cacheName);
        const cachedResponse = await cache.match(request);
        
        if (cachedResponse) {
            // Update cache in background
            fetch(request).then(response => {
                if (response.ok) {
                    cache.put(request, response.clone());
                }
            }).catch(() => {});
            
            return cachedResponse;
        }
        
        const networkResponse = await fetch(request);
        if (networkResponse.ok) {
            cache.put(request, networkResponse.clone());
        }
        return networkResponse;
    } catch (error) {
        console.log('Cache-first strategy failed:', error);
        return new Response('Network error', { status: 503 });
    }
}

// Network-first strategy for API calls
async function networkFirstStrategy(request, cacheName) {
    try {
        const networkResponse = await fetch(request);
        
        if (networkResponse.ok) {
            const cache = await caches.open(cacheName);
            cache.put(request, networkResponse.clone());
        }
        
        return networkResponse;
    } catch (error) {
        console.log('Network failed, trying cache:', error);
        const cache = await caches.open(cacheName);
        const cachedResponse = await cache.match(request);
        
        if (cachedResponse) {
            return cachedResponse;
        }
        
        return new Response('Offline - No cached data available', { 
            status: 503,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ error: 'Offline', message: 'No cached data available' })
        });
    }
}

// Network-first with offline fallback for HTML pages
async function networkFirstWithFallback(request) {
    try {
        const networkResponse = await fetch(request);
        return networkResponse;
    } catch (error) {
        // Return cached main page or offline page
        const cache = await caches.open(STATIC_CACHE);
        const cachedResponse = await cache.match('/');
        
        if (cachedResponse) {
            return cachedResponse;
        }
        
        return new Response(`
            <!DOCTYPE html>
            <html>
            <head>
                <title>Literary Analyst - Offline</title>
                <meta name="viewport" content="width=device-width, initial-scale=1">
                <style>
                    body {
                        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                        background: linear-gradient(135deg, #0c0c0c 0%, #1a1a1a 50%, #2d2d2d 100%);
                        color: white;
                        display: flex;
                        justify-content: center;
                        align-items: center;
                        min-height: 100vh;
                        margin: 0;
                        text-align: center;
                    }
                    .offline-container {
                        max-width: 500px;
                        padding: 2rem;
                    }
                    .offline-icon {
                        font-size: 4rem;
                        color: #00d4ff;
                        margin-bottom: 1rem;
                    }
                    .retry-btn {
                        background: linear-gradient(45deg, #00d4ff, #5b86e5);
                        border: none;
                        color: white;
                        padding: 1rem 2rem;
                        border-radius: 50px;
                        cursor: pointer;
                        margin-top: 1rem;
                    }
                </style>
            </head>
            <body>
                <div class="offline-container">
                    <div class="offline-icon">📡</div>
                    <h1>You're Offline</h1>
                    <p>Literary Analyst Agent requires an internet connection for full functionality.</p>
                    <button class="retry-btn" onclick="window.location.reload()">
                        Try Again
                    </button>
                </div>
            </body>
            </html>
        `, {
            headers: { 'Content-Type': 'text/html' }
        });
    }
}

// Handle POST requests
async function handlePostRequest(request) {
    try {
        return await fetch(request);
    } catch (error) {
        return new Response(JSON.stringify({
            error: 'Network unavailable',
            message: 'Unable to process request while offline'
        }), {
            status: 503,
            headers: { 'Content-Type': 'application/json' }
        });
    }
}

// Helper functions
function isStaticFile(url) {
    return url.includes('/static/') || 
           url.includes('cdn.jsdelivr.net') || 
           url.includes('cdnjs.cloudflare.com') ||
           url.includes('fonts.googleapis.com');
}

function isAPIRequest(url) {
    return url.includes('/api/');
}

function isHTMLRequest(request) {
    return request.headers.get('accept').includes('text/html');
}

// Background sync for failed analysis requests
self.addEventListener('sync', event => {
    if (event.tag === 'background-analysis') {
        event.waitUntil(processBackgroundAnalysis());
    }
});

async function processBackgroundAnalysis() {
    // Handle queued analysis requests when back online
    console.log('Processing background analysis requests...');
    // Implementation would depend on how you want to handle offline analysis queue
}

// Push notifications (for future use)
self.addEventListener('push', event => {
    if (event.data) {
        const options = {
            body: event.data.text(),
            icon: '/static/icons/icon-192x192.png',
            badge: '/static/icons/badge-72x72.png',
            vibrate: [200, 100, 200],
            data: {
                dateOfArrival: Date.now(),
                primaryKey: 1
            },
            actions: [
                {
                    action: 'view',
                    title: 'View Analysis',
                    icon: '/static/icons/action-view.png'
                },
                {
                    action: 'dismiss',
                    title: 'Dismiss',
                    icon: '/static/icons/action-dismiss.png'
                }
            ]
        };

        event.waitUntil(
            self.registration.showNotification('Literary Analyst Agent', options)
        );
    }
});

// Handle notification clicks
self.addEventListener('notificationclick', event => {
    event.notification.close();

    if (event.action === 'view') {
        event.waitUntil(
            clients.openWindow('/')
        );
    }
});

console.log('Service Worker: Script loaded');
