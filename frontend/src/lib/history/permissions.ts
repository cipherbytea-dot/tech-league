import type { Role } from "@/lib/api/types";

export interface OwnerCapabilities {
  canDeleteProject: boolean;
  canRunMonitoring: boolean;
  canAcknowledgeAlert: boolean;
}

export function ownerCapabilities(role: Role): OwnerCapabilities {
  const isOwner = role === "pengusul";
  return {
    canAcknowledgeAlert: isOwner,
    canDeleteProject: isOwner,
    canRunMonitoring: isOwner,
  };
}

export function canConfirmDeletion(confirmed: boolean): boolean {
  return confirmed;
}
