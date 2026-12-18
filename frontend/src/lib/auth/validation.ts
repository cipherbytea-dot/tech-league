export interface LoginValues {
  email: string;
  password: string;
}

export interface RegisterValues {
  fullName: string;
  email: string;
  password: string;
  consent: boolean;
}

export interface LoginErrors {
  email?: string;
  password?: string;
}

export interface RegisterErrors extends LoginErrors {
  fullName?: string;
  consent?: string;
}

export interface ResetRequestErrors {
  email?: string;
}

export interface ResetConfirmValues {
  newPassword: string;
  confirmPassword: string;
}

export interface ResetConfirmErrors {
  newPassword?: string;
  confirmPassword?: string;
}

export interface ValidationResult<TErrors> {
  errors: TErrors;
  valid: boolean;
}

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
export const MIN_PASSWORD_LENGTH = 8;
const MAX_NAME_LENGTH = 120;

function emailError(email: string): string | undefined {
  const trimmed = email.trim();
  if (!trimmed) {
    return "Email institusi wajib diisi.";
  }
  if (!EMAIL_PATTERN.test(trimmed)) {
    return "Format email institusi belum valid.";
  }
  return undefined;
}

function result<TErrors extends object>(
  errors: TErrors,
): ValidationResult<TErrors> {
  return { errors, valid: Object.keys(errors).length === 0 };
}

export function validateLogin(
  values: LoginValues,
): ValidationResult<LoginErrors> {
  const errors: LoginErrors = {};
  const email = emailError(values.email);
  if (email) {
    errors.email = email;
  }
  if (!values.password) {
    errors.password = "Kata sandi wajib diisi.";
  }
  return result(errors);
}

export function validateRegister(
  values: RegisterValues,
): ValidationResult<RegisterErrors> {
  const errors: RegisterErrors = {};
  const fullName = values.fullName.trim();
  if (!fullName) {
    errors.fullName = "Nama lengkap dan gelar wajib diisi.";
  } else if (fullName.length > MAX_NAME_LENGTH) {
    errors.fullName = `Nama lengkap maksimal ${MAX_NAME_LENGTH} karakter.`;
  }
  const email = emailError(values.email);
  if (email) {
    errors.email = email;
  }
  if (!values.password) {
    errors.password = "Kata sandi wajib diisi.";
  } else if (values.password.length < MIN_PASSWORD_LENGTH) {
    errors.password = `Kata sandi minimal ${MIN_PASSWORD_LENGTH} karakter.`;
  }
  if (!values.consent) {
    errors.consent = "Persetujuan Kebijakan Privasi wajib dicentang.";
  }
  return result(errors);
}

export function validateResetRequest(
  values: { email: string },
): ValidationResult<ResetRequestErrors> {
  const errors: ResetRequestErrors = {};
  const email = emailError(values.email);
  if (email) {
    errors.email = email;
  }
  return result(errors);
}

export function validateResetConfirm(
  values: ResetConfirmValues,
): ValidationResult<ResetConfirmErrors> {
  const errors: ResetConfirmErrors = {};
  if (!values.newPassword) {
    errors.newPassword = "Kata sandi baru wajib diisi.";
  } else if (values.newPassword.length < MIN_PASSWORD_LENGTH) {
    errors.newPassword = `Kata sandi minimal ${MIN_PASSWORD_LENGTH} karakter.`;
  }
  if (!values.confirmPassword) {
    errors.confirmPassword = "Ulangi kata sandi baru.";
  } else if (values.confirmPassword !== values.newPassword) {
    errors.confirmPassword = "Konfirmasi kata sandi belum sama.";
  }
  return result(errors);
}
