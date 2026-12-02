const CACHE_NAME = 'celcaldas-pwa-v3';

const PRECACHE_ASSETS = [
    '/offline',
    '/static/manifest.json',
    '/static/favicon.ico',
    '/static/img/icons/icon-192x192.png',
    '/static/img/icons/icon-512x512.png',
    '/static/img/celcaldas_wide.png'
];

// Instalación: Precarga únicamente recursos estáticos y página offline
self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then((cache) => {
                return cache.addAll(PRECACHE_ASSETS).catch((err) => {
                    console.warn('[SW] Aviso: Algunos recursos precacheados fallaron (continuando):', err);
                });
            })
            .then(() => self.skipWaiting())
    );
});

// Activación: Limpieza de versiones obsoletas de caché
self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((cacheNames) => {
            return Promise.all(
                cacheNames.map((cache) => {
                    if (cache !== CACHE_NAME) {
                        console.log('[SW] Eliminando caché antiguo:', cache);
                        return caches.delete(cache);
                    }
                })
            );
        }).then(() => self.clients.claim())
    );
});

// Estrategia de Fetch segura para aplicación dinámica con CSRF y sesiones
self.addEventListener('fetch', (event) => {
    if (event.request.method !== 'GET') {
        return;
    }

    const url = new URL(event.request.url);

    // Ignorar esquemas no HTTP(S) (extensiones, chrome-extension, etc.)
    if (!url.protocol.startsWith('http')) {
        return;
    }

    // Rutas dinámicas sensibles que van siempre directo a red
    if (
        url.pathname.startsWith('/auth/') ||
        url.pathname.includes('logout') ||
        url.pathname.startsWith('/api/')
    ) {
        return;
    }

    // Navegación HTML: Network-Only (no cachear HTML con tokens CSRF ni estado de sesión)
    // Solo usar /offline si la red falla realmente.
    if (event.request.mode === 'navigate') {
        event.respondWith(
            fetch(event.request).catch(async () => {
                const offlinePage = await caches.match('/offline');
                if (offlinePage) {
                    return offlinePage;
                }
                return new Response('Sin conexión a internet', {
                    status: 503,
                    statusText: 'Service Unavailable',
                    headers: new Headers({ 'Content-Type': 'text/plain; charset=utf-8' })
                });
            })
        );
        return;
    }

    // Solo cachear recursos estáticos propios (/static/) y CDNs conocidas
    const isStaticAsset =
        (url.origin === self.location.origin && url.pathname.startsWith('/static/')) ||
        url.hostname.includes('fonts.googleapis.com') ||
        url.hostname.includes('fonts.gstatic.com') ||
        url.hostname.includes('cdn.jsdelivr.net') ||
        url.hostname.includes('cdnjs.cloudflare.com');

    if (!isStaticAsset) {
        return;
    }

    event.respondWith(
        caches.match(event.request).then((cachedResponse) => {
            const fetchPromise = fetch(event.request)
                .then((networkResponse) => {
                    if (networkResponse && networkResponse.status === 200 && networkResponse.type !== 'opaque') {
                        const responseClone = networkResponse.clone();
                        caches.open(CACHE_NAME).then((cache) => {
                            cache.put(event.request, responseClone);
                        });
                    }
                    return networkResponse;
                })
                .catch(() => cachedResponse || Response.error());

            return cachedResponse || fetchPromise;
        })
    );
});
