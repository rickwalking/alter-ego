/** The recovery controls of a workspace step and the Retry's toast. */
export interface WorkspaceRecovery {
  reprocessControl: React.ReactNode;
  retryControl: React.ReactNode;
  retryPending: boolean;
  /** The run just broke, and the API does not say yet what can be done. */
  checking: boolean;
  startOverLabel: string;
  retryToast: React.ReactNode;
}
