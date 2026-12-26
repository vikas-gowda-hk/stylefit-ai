import type { FieldValues, Path, UseFormSetError } from "react-hook-form";
import { z } from "zod";
import { ApiError } from "@/services/http";

/** These rules mirror the backend's. The server always checks again. */
const phonePattern = /^\+?[0-9][0-9\s()-]{8,16}$/;
const required = (message: string) => z.string().trim().min(1, message);

export const emailField = required("Enter your email.").pipe(z.email("Enter a valid email, like name@example.com."));
export const passwordField = z
  .string()
  .min(8, "Use at least 8 characters.")
  .max(128, "Use at most 128 characters.")
  .regex(/[A-Za-z]/, "Include at least one letter.")
  .regex(/\d/, "Include at least one number.");
export const phoneField = required("Enter a phone number.").regex(phonePattern, "Enter a valid phone number with 10 to 14 digits.");
export const optionalPhoneField = z.union([z.literal(""), phoneField]);

export const loginSchema = z.object({ email: emailField, password: required("Enter your password.") });

export const registerSchema = z
  .object({
    full_name: z.string().trim().min(2, "Enter your full name.").max(120, "Use at most 120 characters."),
    email: emailField,
    phone: optionalPhoneField,
    password: passwordField,
    confirm_password: required("Enter the password again."),
  })
  .refine((data) => data.password === data.confirm_password, { path: ["confirm_password"], message: "The two passwords do not match." });

export const resetSchema = z
  .object({ password: passwordField, confirm_password: required("Enter the password again.") })
  .refine((data) => data.password === data.confirm_password, { path: ["confirm_password"], message: "The two passwords do not match." });

export const addressSchema = z.object({
  full_name: required("Enter the recipient's name.").max(120),
  phone: phoneField,
  line1: z.string().trim().min(3, "Enter a house number and street.").max(200),
  line2: z.string().trim().max(200),
  city: z.string().trim().min(2, "Enter a city or town.").max(80),
  state: z.string().trim().min(2, "Choose a state.").max(80),
  pincode: z.string().trim().regex(/^[1-9][0-9]{5}$/, "Enter a 6-digit PIN code."),
});
export type AddressForm = z.infer<typeof addressSchema>;

const optionalNumber = (min: number, max: number, message: string) =>
  z.string().trim().refine((value) => value === "" || (/^\d+$/.test(value) && Number(value) >= min && Number(value) <= max), message);

export const profileSchema = z.object({
  full_name: required("Enter your name.").max(120),
  email: emailField,
  phone: optionalPhoneField,
  current_password: z.string(),
  shopping_for: z.enum(["", "men", "women", "unisex"]),
  height_cm: optionalNumber(90, 250, "Enter a height from 90 to 250 cm, or leave it empty."),
  weight_kg: optionalNumber(20, 300, "Enter a weight from 20 to 300 kg, or leave it empty."),
  preferred_size: z.string(),
  location: z.string().trim().max(120),
});

export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong. Try again.";
}

/** Put server-side field errors next to their inputs. Returns a message for anything left over. */
export function applyServerErrors<F extends FieldValues>(error: unknown, setError: UseFormSetError<F>, known: readonly Path<F>[]): string | null {
  if (!(error instanceof ApiError)) return errorMessage(error);
  const matched = known.filter((name) => error.fields[name]);
  matched.forEach((name) => setError(name, { message: error.fields[name] }));
  return matched.length ? null : error.message;
}

export const IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];

/** Quick local check before uploading. Returns an error message, or null when the file looks fine. */
export function checkImageFile(file: File, maxMb: number): string | null {
  if (!IMAGE_TYPES.includes(file.type)) return "Choose a JPG, PNG or WebP image.";
  if (file.size === 0) return "This file is empty. Choose another one.";
  if (file.size > maxMb * 1024 * 1024) return `This image is ${(file.size / 1024 / 1024).toFixed(1)} MB. The limit is ${maxMb} MB.`;
  return null;
}

export const INDIAN_STATES = [
  "Andaman and Nicobar Islands", "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chandigarh", "Chhattisgarh",
  "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jammu and Kashmir", "Jharkhand",
  "Karnataka", "Kerala", "Ladakh", "Lakshadweep", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha",
  "Puducherry", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
];
