export type LanguageCode = 'es' | 'fr' | 'de' | 'it' | 'ar' | 'ru' | 'pt' | 'zh' | 'tp'
export type NativeCode = 'en'

export type PracticeMode = 'listen-repeat' | 'active-recall'
export type PracticeType = 'sentences' | 'dialogues' | 'narrations'

export interface Sentence {
  id: string
  en: string
  target: string
  audioUrl?: string | null
  audioDuration?: number | null
  speaker?: string | null
}

export interface DialogueLine {
  speaker: string
  en: string
  target: string
  audioUrl?: string | null
}

export interface Dialogue {
  id: string
  title: string
  titleTarget: string
  lines: DialogueLine[]
}

export interface Narration {
  id: string
  title: string
  titleTarget: string
  paragraphs: { en: string; target: string; audioUrl?: string | null }[]
}

export interface Island {
  id: string
  name: string
  nameTarget: string
  description: string
  sentences: Sentence[]
  dialogues?: Dialogue[]
  narrations?: Narration[]
  tag?: 'hot' | 'popular' | 'new'
  isProOnly?: boolean
}

export interface Topic {
  id: string
  name: string
  description: string
  icon: string
  tag?: 'hot' | 'popular' | 'new'
  islands: Island[]
}

export interface VocabWord {
  id: string
  en: string
  target: string
  mnemonic?: string
  audioUrl?: string | null
  audioDuration?: number | null
}

export interface VocabCategory {
  id: string
  sourceId?: number
  name: string
  nameTarget?: string
  description?: string
  descriptionTarget?: string
  level: 'beginner' | 'intermediate' | 'advanced'
  displayOrder?: number
  words: VocabWord[]
}

export interface LanguagePack {
  code: LanguageCode
  name: string
  nativeName: string
  flag: string
  speechLang: string
  topics: Topic[]
  vocabulary: VocabCategory[]
}

export interface SentenceProgress {
  stars: number // 0-5
  revealed?: boolean
}

export type RecentLessonKind = 'island' | 'vocab'

export interface RecentLesson {
  id: string
  kind: RecentLessonKind
  language: LanguageCode
  title: string
  href: string
  visitedAt: number
}

export interface AppState {
  nativeLanguage: NativeCode
  targetLanguage: LanguageCode | null
  onboarded: boolean
  sentenceProgress: Record<string, SentenceProgress> // key: `${lang}:${sentenceId}`
  collections: string[] // sentence ids with lang prefix
  recentLessons: RecentLesson[]
  practiceMinutes: number
  sessionsToday: number
  lastPracticeDate: string | null
  settings: PracticeSettings
}

export interface PracticeSettings {
  repetitions: number
  pauseSeconds: number
  mode: PracticeMode
  showTargetFirst: boolean
  autoPlay: boolean
}
