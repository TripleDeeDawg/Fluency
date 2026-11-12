import type { LanguageCode, LanguagePack } from '../types'

/** Minimal stubs so the app boots before /content/{code}.json loads. */
export function stubPack(
  code: LanguageCode,
  name: string,
  nativeName: string,
  flag: string,
  speechLang: string,
): LanguagePack {
  return {
    code,
    name,
    nativeName,
    flag,
    speechLang,
    topics: [],
    vocabulary: [],
  }
}
