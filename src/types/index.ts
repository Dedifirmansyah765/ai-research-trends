export interface Metadata {
  total_articles?: number; total_ai_articles?: number; total_topics?: number
  topics_legacy_model?: number; topics_emerging_model?: number
  coverage_start?: number; coverage_end?: string; dataset_version?: string
  last_updated?: string; noise_share_latest_year?: number; schema_version?: number
  momentum_method?: { window_recent?: string; window_previous?: string }
}
export type YearlyStats = Record<string, { ai_articles: number; partial?: boolean }>
export type Momentum = 'increasing' | 'stable' | 'decreasing' | 'insufficient_data' | 'unknown'
export interface TopicIndexItem {
  id: string; source: 'legacy_model' | 'emerging_model'; label: string; keywords?: string[]
  total: number; first_year?: number | null; last_year?: number | null; momentum: Momentum
  share_change_pp?: number | null; spark?: number[]
}
export interface TopicDetail {
  yearly?: Record<string, number>
  momentum?: { direction: Momentum; share_change_pp?: number | null; articles_12m?: number }
}
export interface TopicExample { id: string; title: string; created: string }
