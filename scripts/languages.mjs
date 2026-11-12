/** Shared HyperLingua language registry for scrape + mirror scripts. */

export const LANGUAGES = [
  {
    hlCode: 'es-ES',
    shortCode: 'es',
    flag: '🇪🇸',
    name: 'Spanish',
    nativeName: 'Español',
    speechLang: 'es-ES',
  },
  {
    hlCode: 'fr-FR',
    shortCode: 'fr',
    flag: '🇫🇷',
    name: 'French',
    nativeName: 'Français',
    speechLang: 'fr-FR',
  },
  {
    hlCode: 'de-DE',
    shortCode: 'de',
    flag: '🇩🇪',
    name: 'German',
    nativeName: 'Deutsch',
    speechLang: 'de-DE',
  },
  {
    hlCode: 'it-IT',
    shortCode: 'it',
    flag: '🇮🇹',
    name: 'Italian',
    nativeName: 'Italiano',
    speechLang: 'it-IT',
  },
  {
    hlCode: 'ar-SA',
    shortCode: 'ar',
    flag: '🇸🇦',
    name: 'Arabic',
    nativeName: 'العربية',
    speechLang: 'ar-SA',
  },
  {
    hlCode: 'ru-RU',
    shortCode: 'ru',
    flag: '🇷🇺',
    name: 'Russian',
    nativeName: 'Русский',
    speechLang: 'ru-RU',
  },
  {
    hlCode: 'pt-BR',
    shortCode: 'pt',
    flag: '🇧🇷',
    name: 'Portuguese (Brazil)',
    nativeName: 'Português (Brasil)',
    speechLang: 'pt-BR',
  },
  {
    hlCode: 'zh-CN',
    shortCode: 'zh',
    flag: '🇨🇳',
    name: 'Chinese (Simplified)',
    nativeName: '简体中文',
    speechLang: 'zh-CN',
  },
  {
    hlCode: 'tp',
    shortCode: 'tp',
    flag: '🌴',
    name: 'Toki Pona',
    nativeName: 'toki pona',
    speechLang: 'en-US',
  },
]

export const SHORT_CODES = LANGUAGES.map((l) => l.shortCode)

export function contentFiles() {
  return LANGUAGES.flatMap((l) => [`${l.shortCode}.json`, `vocab-${l.shortCode}.json`])
}
