// Initialize Telegram WebApp
const tg = window.Telegram.WebApp;
tg.expand();
tg.ready();

// Apply Telegram theme colors
document.documentElement.style.setProperty('--tg-theme-bg-color', tg.themeParams.bg_color || '#ffffff');
document.documentElement.style.setProperty('--tg-theme-text-color', tg.themeParams.text_color || '#000000');
document.documentElement.style.setProperty('--tg-theme-hint-color', tg.themeParams.hint_color || '#999999');
document.documentElement.style.setProperty('--tg-theme-link-color', tg.themeParams.link_color || '#2481cc');
document.documentElement.style.setProperty('--tg-theme-button-color', tg.themeParams.button_color || '#2481cc');
document.documentElement.style.setProperty('--tg-theme-button-text-color', tg.themeParams.button_text_color || '#ffffff');
document.documentElement.style.setProperty('--tg-theme-secondary-bg-color', tg.themeParams.secondary_bg_color || '#f4f4f5');

// Demo data (in production, fetch from API)
const services = [
    { id: 1, name: "Женская стрижка", description: "Стрижка любой сложности", price: 2500, duration: 60, category: "Волосы" },
    { id: 2, name: "Мужская стрижка", description: "Классическая мужская стрижка", price: 1500, duration: 45, category: "Волосы" },
    { id: 3, name: "Окрашивание", description: "Окрашивание в один тон", price: 5000, duration: 120, category: "Волосы" },
    { id: 4, name: "Маникюр", description: "Классический маникюр", price: 1800, duration: 60, category: "Ногти" },
    { id: 5, name: "Маникюр + гель-лак", description: "Маникюр с покрытием гель-лак", price: 2800, duration: 90, category: "Ногти" },
    { id: 6, name: "Педикюр", description: "Классический педикюр", price: 2500, duration: 75, category: "Ногти" },
    { id: 7, name: "Массаж спины", description: "Расслабляющий массаж", price: 3000, duration: 45, category: "Массаж" },
    { id: 8, name: "Общий массаж", description: "Массаж всего тела", price: 4500, duration: 90, category: "Массаж" },
];

const categoryEmoji = {
    "Волосы": "💇",
    "Ногти": "💅",
    "Массаж": "💆",
};

let selectedCategory = null;

function getCategories() {
    return [...new Set(services.map(s => s.category))];
}

function renderCategories() {
    const container = document.getElementById('categories');
    const categories = getCategories();

    container.innerHTML = `
        <button class="category-btn ${!selectedCategory ? 'active' : ''}" onclick="selectCategory(null)">
            Все
        </button>
        ${categories.map(cat => `
            <button class="category-btn ${selectedCategory === cat ? 'active' : ''}" onclick="selectCategory('${cat}')">
                ${categoryEmoji[cat] || '✨'} ${cat}
            </button>
        `).join('')}
    `;
}

function renderServices() {
    const container = document.getElementById('services-list');
    const filtered = selectedCategory
        ? services.filter(s => s.category === selectedCategory)
        : services;

    if (filtered.length === 0) {
        container.innerHTML = '<div class="empty-state">Услуги не найдены</div>';
        return;
    }

    container.innerHTML = filtered.map(service => `
        <div class="service-card" onclick="selectService(${service.id})">
            <div class="service-header">
                <span class="service-name">${service.name}</span>
                <span class="service-price">${service.price}₽</span>
            </div>
            <div class="service-description">${service.description}</div>
            <div class="service-duration">${service.duration} мин</div>
        </div>
    `).join('');
}

function selectCategory(category) {
    selectedCategory = category;
    renderCategories();
    renderServices();
}

function selectService(serviceId) {
    const service = services.find(s => s.id === serviceId);
    if (service) {
        // Send data back to bot
        tg.sendData(JSON.stringify({
            action: 'book_service',
            service_id: service.id,
            service_name: service.name,
        }));
    }
}

// Initial render
renderCategories();
renderServices();
