import type {
  ArtifactItem,
  AuditLogItem,
  ProjectDetail,
  ProjectMonitoring,
  ProjectRunItem,
  Reference,
  RevisionDiff,
  Role,
} from "@/lib/api/types";

export interface HistoryData {
  project: ProjectDetail;
  runs: ProjectRunItem[];
  audit: AuditLogItem[];
  artifacts: ArtifactItem[];
  monitoring: ProjectMonitoring;
  references: Reference[];
  role: Role;
}

export interface CompareData {
  project: ProjectDetail;
  diff: RevisionDiff;
  role: Role;
}
