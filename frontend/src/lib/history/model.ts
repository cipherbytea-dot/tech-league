import type { StatusTone } from "@/lib/tracking/labels";

export type HistoryScenario = "terkirim" | "draf" | "kosong";
export type HistoryView = "utama" | "bandingkan" | "lampiran";

export interface HistoryNotice {
  message: string;
  tone: StatusTone;
}

export interface HistoryVersion {
  id: string;
  version: string;
  title: string;
  statusLabel: string;
  statusTone: StatusTone;
  formatLabel: string;
  createdAt: string | null;
  dateLabel: string;
  summary: string;
  filename: string | null;
  documentId: string | null;
  isFinal: boolean;
  footerMeta: string | null;
  findingCodes: string[];
  fixedCodes: string[];
  compareKey: string | null;
}

export interface MonitoringRow {
  referenceId: string;
  citation: string;
  detail: string;
  source: string;
  statusLabel: string;
  statusTone: StatusTone;
  lastCheckedLabel: string;
  isActive: boolean;
}

export interface MonitoringAlertView {
  id: string;
  referenceId: string;
  kindLabel: string;
  message: string;
  createdAtLabel: string;
  acknowledged: boolean;
  acknowledgedLabel: string | null;
}

export interface MonitoringView {
  available: boolean;
  totalJobs: number;
  activeJobs: number;
  lastCheckedAt: string | null;
  lastCheckedLabel: string;
  rows: MonitoringRow[];
  alerts: MonitoringAlertView[];
  notice: string | null;
  canRunNow: boolean;
  canAcknowledge: boolean;
}

export interface AuditEntryView {
  id: string;
  createdAt: string;
  timeLabel: string;
  actorLabel: string;
  actionLabel: string;
}

export interface VersionChange {
  id: string;
  title: string;
  meta: string;
  beforeLabel: string;
  beforeText: string;
  afterLabel: string;
  afterText: string;
  statusLabel: string;
  statusTone: StatusTone;
}

export interface ComparisonView {
  key: string;
  baseVersion: string;
  outputVersion: string;
  baseTitle: string;
  baseDateLabel: string;
  outputTitle: string;
  outputDateLabel: string;
  changes: VersionChange[];
  summaryLabel: string;
  available: boolean;
  notice: string | null;
}

export interface RetentionView {
  consentAt: string | null;
  expiresAt: string | null;
  daysLeft: number | null;
  windowDays: number | null;
  label: string;
  detail: string;
  savedLabel: string;
}

export interface AppendixComplianceCard {
  label: string;
  value: string;
  tone: StatusTone;
}

export interface AppendixChangeRow {
  label: string;
  before: string;
  after: string;
}

export interface AppendixSignature {
  role: string;
  name: string;
  dateLabel: string;
}

export interface AppendixData {
  id: string;
  filename: string;
  generatedLabel: string;
  projectTitle: string;
  schemeName: string;
  statusLabel: string;
  statusTone: StatusTone;
  pengusulName: string;
  peninjauName: string;
  complianceCards: AppendixComplianceCard[];
  changes: AppendixChangeRow[];
  signatures: AppendixSignature[];
  disclaimer: string;
  artifactId: string | null;
}

export interface HistorySummaryCard {
  key: "latest" | "monitoring" | "retention";
  label: string;
  value: string;
  detail: string;
  tone: StatusTone;
}

export interface HistoryData {
  projectId: string;
  title: string;
  schemeName: string;
  subtitle: string;
  latestVersion: string;
  latestChipLabel: string;
  latestChipTone: StatusTone;
  latestDetail: string;
  retention: RetentionView;
  summaryCards: HistorySummaryCard[];
  versions: HistoryVersion[];
  monitoring: MonitoringView;
  audit: AuditEntryView[];
  auditNotice: string | null;
  comparisons: Record<string, ComparisonView>;
  compareOptions: Array<{ key: string; label: string }>;
  appendix: AppendixData;
  finalFilename: string | null;
  finalDocumentId: string | null;
  finalArtifactId: string | null;
  canManage: boolean;
  notices: string[];
  deleted: boolean;
}

export const APPENDIX_DISCLAIMER =
  "Lampiran ini adalah hasil alat bantu pemeriksaan awal Telisik, bukan keputusan resmi pemberi hibah. Naskah tidak dipakai melatih AI dan terhapus otomatis sesuai masa simpan.";
