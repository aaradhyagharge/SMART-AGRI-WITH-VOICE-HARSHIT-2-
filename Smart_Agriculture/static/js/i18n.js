// ==========================================
// SMART AGRICULTURE - I18N MODULE
// Multi-language support system
// ==========================================

const I18n = (function() {
    'use strict';

    // Available languages
    const LANGUAGES = {
        'en': { name: 'English', nativeName: 'English', flag: '🇺🇸' },
        'hi': { name: 'Hindi', nativeName: 'हिन्दी', flag: '🇮🇳' },
        'es': { name: 'Spanish', nativeName: 'Español', flag: '🇪🇸' }
    };

    // Default language
    const DEFAULT_LANG = 'en';

    // Current language
    let currentLang = DEFAULT_LANG;

    // Translations cache
    let translations = {};

    // DOM elements that need translation
    let translatedElements = [];

    // ==========================================
    // INITIALIZATION
    // ==========================================

    async function init() {
        // Load saved language preference
        const savedLang = localStorage.getItem('smartfarm_language');
        if (savedLang && LANGUAGES[savedLang]) {
            currentLang = savedLang;
        }

        // Load default language translations
        await loadLanguage(currentLang);

        // Create language selector in sidebar
        createLanguageSelector();

        // Apply translations to existing elements
        applyTranslations();

        // Listen for language changes
        window.addEventListener('languageChanged', (e) => {
            applyTranslations();
        });

        console.log(`[I18n] Initialized with language: ${currentLang}`);
    }

    // ==========================================
    // LANGUAGE LOADING
    // ==========================================

    async function loadLanguage(lang) {
        if (translations[lang]) {
            return translations[lang];
        }

        try {
            const response = await fetch(`/static/locales/${lang}.json`);
            if (!response.ok) {
                throw new Error(`Failed to load ${lang}.json`);
            }
            translations[lang] = await response.json();
            return translations[lang];
        } catch (error) {
            console.error(`[I18n] Error loading language ${lang}:`, error);
            // Fallback to English
            if (lang !== DEFAULT_LANG) {
                return loadLanguage(DEFAULT_LANG);
            }
            return {};
        }
    }

    // ==========================================
    // LANGUAGE SWITCHING
    // ==========================================

    async function setLanguage(lang) {
        if (!LANGUAGES[lang]) {
            console.warn(`[I18n] Unknown language: ${lang}`);
            return false;
        }

        if (lang === currentLang) {
            return true;
        }

        // Show loading state
        const selector = document.getElementById('languageSelector');
        if (selector) {
            selector.disabled = true;
        }

        try {
            await loadLanguage(lang);
            currentLang = lang;
            localStorage.setItem('smartfarm_language', lang);

            // Update selector UI
            updateLanguageSelectorUI();

            // Apply translations
            applyTranslations();

            // Dispatch event for other modules
            window.dispatchEvent(new CustomEvent('languageChanged', { detail: { language: lang } }));

            console.log(`[I18n] Language changed to: ${lang}`);
            return true;
        } catch (error) {
            console.error(`[I18n] Failed to change language:`, error);
            return false;
        } finally {
            if (selector) {
                selector.disabled = false;
            }
        }
    }

    function getCurrentLanguage() {
        return currentLang;
    }

    function getAvailableLanguages() {
        return Object.entries(LANGUAGES).map(([code, info]) => ({
            code,
            ...info
        }));
    }

    // ==========================================
    // TRANSLATION FUNCTIONS
    // ==========================================

    function t(key, params = {}) {
        const keys = key.split('.');
        let result = translations[currentLang];

        for (const k of keys) {
            if (result && typeof result === 'object' && k in result) {
                result = result[k];
            } else {
                // Fallback to English
                result = translations[DEFAULT_LANG];
                for (const fk of keys) {
                    if (result && typeof result === 'object' && fk in result) {
                        result = result[fk];
                    } else {
                        return key; // Return key if not found
                    }
                }
                break;
            }
        }

        if (typeof result !== 'string') {
            return key;
        }

        // Replace parameters
        return result.replace(/\{\{(\w+)\}\}/g, (match, param) => {
            return params[param] !== undefined ? params[param] : match;
        });
    }

    // Translate with HTML support (for elements with innerHTML)
    function tHtml(key, params = {}) {
        return t(key, params);
    }

    // ==========================================
    // APPLY TRANSLATIONS TO DOM
    // ==========================================

    function applyTranslations() {
        // Translate elements with data-i18n attribute
        document.querySelectorAll('[data-i18n]').forEach(element => {
            const key = element.getAttribute('data-i18n');
            const translation = t(key);

            if (element.tagName === 'INPUT' || element.tagName === 'TEXTAREA') {
                if (element.type === 'submit' || element.type === 'button') {
                    element.value = translation;
                } else {
                    element.placeholder = translation;
                }
            } else if (element.tagName === 'OPTION') {
                element.textContent = translation;
            } else {
                element.textContent = translation;
            }
        });

        // Translate elements with data-i18n-html attribute
        document.querySelectorAll('[data-i18n-html]').forEach(element => {
            const key = element.getAttribute('data-i18n-html');
            const translation = tHtml(key);
            element.innerHTML = translation;
        });

        // Translate elements with data-i18n-title attribute
        document.querySelectorAll('[data-i18n-title]').forEach(element => {
            const key = element.getAttribute('data-i18n-title');
            const translation = t(key);
            element.title = translation;
        });

        // Translate elements with data-i18n-attr attribute (for arbitrary attributes)
        document.querySelectorAll('[data-i18n-attr]').forEach(element => {
            const attrKey = element.getAttribute('data-i18n-attr');
            const [attr, key] = attrKey.split(':');
            if (attr && key) {
                const translation = t(key);
                element.setAttribute(attr, translation);
            }
        });

        // Update language selector display
        updateLanguageSelectorUI();
    }

    // ==========================================
    // LANGUAGE SELECTOR UI
    // ==========================================

    function createLanguageSelector() {
        // Find sidebar bottom area
        const sidebarBottom = document.querySelector('.sidebar-bottom');
        if (!sidebarBottom) return;

        // Create language selector container
        const langContainer = document.createElement('div');
        langContainer.className = 'language-selector-container';
        langContainer.style.cssText = `
            margin-top: 20px;
            padding-top: 15px;
            border-top: 1px solid rgba(255,255,255,0.1);
        `;

        langContainer.innerHTML = `
            <div style="font-size: 10px; color: #9bb8a5; margin-bottom: 8px; letter-spacing: 1px;">
                LANGUAGE / भाषा / IDIOMA
            </div>
            <select id="languageSelector" class="language-selector" style="
                width: 100%;
                padding: 10px 12px;
                background: #286b4a;
                border: 1px solid #3a7d5a;
                border-radius: 8px;
                color: white;
                font-family: inherit;
                font-size: 13px;
                cursor: pointer;
                appearance: none;
                background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='2'%3E%3Cpolyline points='6 9 12 15 18 9'%3E%3C/polyline%3E%3C/svg%3E");
                background-repeat: no-repeat;
                background-position: right 12px center;
                padding-right: 36px;
            ">
            </select>
        `;

        sidebarBottom.appendChild(langContainer);

        // Populate selector
        updateLanguageSelectorUI();

        // Add event listener
        const selector = document.getElementById('languageSelector');
        if (selector) {
            selector.addEventListener('change', (e) => {
                setLanguage(e.target.value);
            });
        }
    }

    function updateLanguageSelectorUI() {
        const selector = document.getElementById('languageSelector');
        if (!selector) return;

        const current = LANGUAGES[currentLang];
        selector.innerHTML = '';

        Object.entries(LANGUAGES).forEach(([code, info]) => {
            const option = document.createElement('option');
            option.value = code;
            option.textContent = `${info.flag} ${info.nativeName}`;
            option.selected = code === currentLang;
            selector.appendChild(option);
        });
    }

    // ==========================================
    // HELPER: Register dynamic elements for translation
    // ==========================================

    function registerElement(element, key, type = 'text') {
        element.setAttribute(`data-i18n${type !== 'text' ? `-${type}` : ''}`, key);
        translatedElements.push({ element, key, type });
    }

    function translateElement(element, key, type = 'text') {
        const translation = t(key);
        if (type === 'html') {
            element.innerHTML = translation;
        } else if (type === 'placeholder') {
            element.placeholder = translation;
        } else if (type === 'value') {
            element.value = translation;
        } else if (type === 'title') {
            element.title = translation;
        } else {
            element.textContent = translation;
        }
    }

    // ==========================================
    // PUBLIC API
    // ==========================================

    return {
        init,
        setLanguage,
        getCurrentLanguage,
        getAvailableLanguages,
        t,
        tHtml,
        applyTranslations,
        registerElement,
        translateElement,
        LANGUAGES
    };
})();

// Auto-initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => I18n.init());
} else {
    I18n.init();
}

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = I18n;
}