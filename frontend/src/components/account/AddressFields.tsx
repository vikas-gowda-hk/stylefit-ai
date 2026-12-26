import type { FieldErrors, UseFormRegister } from "react-hook-form";
import { SelectField, TextField } from "@/components/ui";
import { INDIAN_STATES, type AddressForm } from "@/utils/validation";

export const EMPTY_ADDRESS: AddressForm = { full_name: "", phone: "", line1: "", line2: "", city: "", state: "", pincode: "" };
export const ADDRESS_FIELDS = ["full_name", "phone", "line1", "line2", "city", "state", "pincode"] as const;

export function AddressFields({ register, errors }: { register: UseFormRegister<AddressForm>; errors: FieldErrors<AddressForm> }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <TextField label="Full name" autoComplete="shipping name" error={errors.full_name?.message} {...register("full_name")} />
      <TextField label="Phone" type="tel" autoComplete="shipping tel" error={errors.phone?.message} {...register("phone")} />
      <TextField label="House and street" autoComplete="shipping address-line1" className="sm:col-span-2" error={errors.line1?.message} {...register("line1")} />
      <TextField label="Area or landmark" optional autoComplete="shipping address-line2" className="sm:col-span-2" error={errors.line2?.message} {...register("line2")} />
      <TextField label="City or town" autoComplete="shipping address-level2" error={errors.city?.message} {...register("city")} />
      <TextField label="PIN code" inputMode="numeric" maxLength={6} autoComplete="shipping postal-code" error={errors.pincode?.message} {...register("pincode")} />
      <SelectField label="State" autoComplete="shipping address-level1" className="sm:col-span-2" error={errors.state?.message} {...register("state")}>
        <option value="">Choose a state</option>
        {INDIAN_STATES.map((state) => (
          <option key={state}>{state}</option>
        ))}
      </SelectField>
    </div>
  );
}
