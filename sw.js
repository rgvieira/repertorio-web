const CACHE_NAME = 'repertorio-cache-v1';
const urlsToCache = [
    '/',
    '/templates/index.html',
    '/templates/base.html',
    '/static//styles.css', // Se você tiver um arquivo CSS
    '/static/favicon//icon-192x192.png',
    '/static/favicon//icon-512x512.png'
];

// Instala o service worker e abre o cache com os arquivos
self.addEventListener('install', event => {
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then(cache => {
                console.log('Cache aberto');
                return cache.addAll(urlsToCache);
            })
    );
});

// Intercepta as requisições e serve do cache se disponível
self.addEventListener('fetch', event => {
    event.respondWith(
        caches.match(event.request)
            .then(response => {
                // Se o recurso está no cache, retorna ele. Se não, busca na rede.
                return response || fetch(event.request);
            })
    );
});
