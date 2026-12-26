import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Camera, MapPin, Plus, Trash2 } from "lucide-react";
import { useRef, useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { ADDRESS_FIELDS, AddressFields, EMPTY_ADDRESS } from "@/components/account/AddressFields";
import { Button, Dialog, PageHeader, SelectField, TextField } from "@/components/ui";
import { useAuth } from "@/context/auth";
import { useToast } from "@/context/toast";
import { usePageTitle } from "@/hooks/usePageTitle";
import { usePrivateImage } from "@/hooks/usePrivateImage";
import { userApi } from "@/services/api";
import { requestBlob } from "@/services/http";
import type { Address, User } from "@/types/api";
import { IMAGE_TYPES, addressSchema, applyServerErrors, checkImageFile, errorMessage, profileSchema } from "@/utils/validation";

const SIZES = ["XS", "S", "M", "L", "XL", "XXL", "26", "28", "30", "32", "34", "36", "38"];

function PhotoEditor({ user }: { user: User }) {
  const { setUser } = useAuth();
  const toast = useToast();
  const client = useQueryClient();
  const input = useRef<HTMLInputElement>(null);
  const photo = usePrivateImage(["profile"], (signal) => requestBlob("/users/me/photo", signal), user.profile.has_photo);
  const change = useMutation({
    mutationFn: (file: File | null) => (file ? userApi.uploadPhoto(file) : userApi.deletePhoto()),
    onSuccess: async (updated, file) => {
      if (file) await client.invalidateQueries({ queryKey: ["private-image", "profile"] });
      else client.removeQueries({ queryKey: ["private-image", "profile"] });
      setUser(updated);
      toast.success(file ? "Profile photo updated." : "Profile photo removed.");
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  return (
    <div className="flex items-center gap-5">
      <div className="grid size-24 shrink-0 place-items-center overflow-hidden rounded-full bg-primary text-3xl font-bold text-on-primary">
        {user.profile.has_photo && photo.url ? <img src={photo.url} alt="Your profile" className="size-full object-cover" /> : user.full_name.charAt(0).toUpperCase()}
      </div>
      <div className="flex flex-wrap gap-2">
        <input
          ref={input}
          type="file"
          accept={IMAGE_TYPES.join(",")}
          className="sr-only"
          tabIndex={-1}
          aria-label="Profile photo"
          onChange={(event) => {
            const file = event.target.files?.[0];
            event.target.value = "";
            if (!file) return;
            const problem = checkImageFile(file, 10);
            if (problem) toast.error(problem);
            else change.mutate(file);
          }}
        />
        <Button variant="outline" size="sm" icon={Camera} onClick={() => input.current?.click()} loading={change.isPending}>
          {user.profile.has_photo ? "Change photo" : "Add photo"}
        </Button>
        {user.profile.has_photo && (
          <Button variant="quiet" size="sm" icon={Trash2} onClick={() => change.mutate(null)}>
            Remove
          </Button>
        )}
      </div>
    </div>
  );
}

const PROFILE_FIELDS = ["full_name", "email", "phone", "current_password", "height_cm", "weight_kg", "preferred_size", "location"] as const;

function ProfileForm({ user }: { user: User }) {
  const { setUser } = useAuth();
  const toast = useToast();
  const { register, handleSubmit, control, reset, setError, formState: { errors, isSubmitting, isDirty } } = useForm({
    resolver: zodResolver(profileSchema),
    defaultValues: toForm(user),
  });
  const emailChanged = useWatch({ control, name: "email" }).trim().toLowerCase() !== user.email;
  const submit = handleSubmit(async (data) => {
    try {
      const updated = await userApi.update({
        full_name: data.full_name,
        phone: data.phone || null,
        shopping_for: data.shopping_for || null,
        height_cm: data.height_cm ? Number(data.height_cm) : null,
        weight_kg: data.weight_kg ? Number(data.weight_kg) : null,
        preferred_size: data.preferred_size || null,
        location: data.location || null,
        ...(emailChanged ? { email: data.email, current_password: data.current_password } : {}),
      });
      setUser(updated);
      reset(toForm(updated));
      toast.success(emailChanged ? "Profile saved. Check your new inbox for a verification link." : "Profile saved.");
    } catch (error) {
      const message = applyServerErrors(error, setError, PROFILE_FIELDS);
      if (message) toast.error(message);
    }
  });
  return (
    <form onSubmit={submit} noValidate className="mt-8 grid max-w-2xl gap-5 sm:grid-cols-2">
      <TextField label="Full name" autoComplete="name" error={errors.full_name?.message} {...register("full_name")} />
      <TextField label="Phone" type="tel" optional autoComplete="tel" error={errors.phone?.message} {...register("phone")} />
      <TextField label="Email" type="email" autoComplete="email" className={emailChanged ? "" : "sm:col-span-2"} error={errors.email?.message} {...register("email")} />
      {emailChanged && <TextField label="Current password" type="password" autoComplete="current-password" hint="Needed to change your email." error={errors.current_password?.message} {...register("current_password")} />}
      <SelectField label="Shopping for" {...register("shopping_for")}>
        <option value="">No preference</option>
        <option value="men">Men’s clothing</option>
        <option value="women">Women’s clothing</option>
        <option value="unisex">All clothing</option>
      </SelectField>
      <SelectField label="Usual size" optional {...register("preferred_size")}>
        <option value="">Not set</option>
        {SIZES.map((size) => (
          <option key={size}>{size}</option>
        ))}
      </SelectField>
      <TextField label="Height in cm" optional inputMode="numeric" error={errors.height_cm?.message} {...register("height_cm")} />
      <TextField label="Weight in kg" optional inputMode="numeric" error={errors.weight_kg?.message} {...register("weight_kg")} />
      <TextField label="Location" optional className="sm:col-span-2" autoComplete="address-level2" error={errors.location?.message} {...register("location")} />
      <div className="sm:col-span-2">
        <Button type="submit" loading={isSubmitting} disabled={!isDirty}>
          Save profile
        </Button>
      </div>
    </form>
  );
}

const toForm = (user: User) => ({
  full_name: user.full_name,
  email: user.email,
  phone: user.phone ?? "",
  current_password: "",
  shopping_for: user.profile.shopping_for ?? ("" as const),
  height_cm: user.profile.height_cm?.toString() ?? "",
  weight_kg: user.profile.weight_kg?.toString() ?? "",
  preferred_size: user.profile.preferred_size ?? "",
  location: user.profile.location ?? "",
});

function AddressDialog({ address, onClose }: { address: Address | "new"; onClose: () => void }) {
  const client = useQueryClient();
  const toast = useToast();
  const isNew = address === "new";
  const { register, handleSubmit, setError, formState: { errors, isSubmitting } } = useForm({
    resolver: zodResolver(addressSchema),
    defaultValues: isNew ? EMPTY_ADDRESS : { ...address, line2: address.line2 ?? "" },
  });
  const submit = handleSubmit(async (data) => {
    const body = { ...data, line2: data.line2 || null, is_default: isNew ? false : address.is_default };
    try {
      await (isNew ? userApi.addAddress(body) : userApi.updateAddress(address.id, body));
      await client.invalidateQueries({ queryKey: ["addresses"] });
      toast.success("Address saved.");
      onClose();
    } catch (error) {
      const message = applyServerErrors(error, setError, ADDRESS_FIELDS);
      if (message) toast.error(message);
    }
  });
  return (
    <form onSubmit={submit} noValidate>
      <AddressFields register={register} errors={errors} />
      <Button type="submit" className="mt-6" loading={isSubmitting}>
        Save address
      </Button>
    </form>
  );
}

function Addresses() {
  const client = useQueryClient();
  const toast = useToast();
  const [editing, setEditing] = useState<Address | "new" | null>(null);
  const addresses = useQuery({ queryKey: ["addresses"], queryFn: userApi.addresses });
  const refresh = () => client.invalidateQueries({ queryKey: ["addresses"] });
  const onError = (error: unknown) => toast.error(errorMessage(error));
  const remove = useMutation({ mutationFn: userApi.deleteAddress, onSuccess: refresh, onError });
  const makeDefault = useMutation({ mutationFn: ({ id, ...data }: Address) => userApi.updateAddress(id, { ...data, is_default: true }), onSuccess: refresh, onError });
  return (
    <section className="mt-16">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-2xl">Saved addresses</h2>
        <Button variant="outline" size="sm" icon={Plus} onClick={() => setEditing("new")}>
          Add address
        </Button>
      </div>
      {addresses.data?.length ? (
        <ul className="mt-4 border-b border-line">
          {addresses.data.map((address) => (
            <li key={address.id} className="flex flex-wrap items-start justify-between gap-4 border-t border-line py-4">
              <div className="flex gap-3">
                <MapPin className="mt-1 size-4 shrink-0 text-muted" aria-hidden />
                <div>
                  <p className="font-semibold">
                    {address.full_name} {address.is_default && <span className="ml-1 font-normal text-muted">(default)</span>}
                  </p>
                  <p className="text-muted">{[address.line1, address.line2, address.city, `${address.state} ${address.pincode}`].filter(Boolean).join(", ")}</p>
                </div>
              </div>
              <div className="flex gap-1">
                {!address.is_default && (
                  <Button variant="quiet" size="sm" onClick={() => makeDefault.mutate(address)}>
                    Make default
                  </Button>
                )}
                <Button variant="quiet" size="sm" onClick={() => setEditing(address)}>
                  Edit
                </Button>
                <Button variant="quiet" size="sm" onClick={() => remove.mutate(address.id)}>
                  Delete
                </Button>
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-4 border-t border-line py-5 text-muted">Add an address to make checkout faster.</p>
      )}
      <Dialog open={editing !== null} onClose={() => setEditing(null)} title={editing === "new" ? "Add address" : "Edit address"}>
        {editing && <AddressDialog address={editing} onClose={() => setEditing(null)} />}
      </Dialog>
    </section>
  );
}

export default function ProfilePage() {
  usePageTitle("Profile");
  const { user } = useAuth();
  if (!user) return null;
  return (
    <div>
      <PageHeader title="Profile">Height, weight and location are optional. They are never shown to anyone else.</PageHeader>
      <PhotoEditor user={user} />
      <ProfileForm user={user} />
      <Addresses />
    </div>
  );
}
