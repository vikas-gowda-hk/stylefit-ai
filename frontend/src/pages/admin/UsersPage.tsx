import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Users } from "lucide-react";
import { useState } from "react";
import { AdminSearch, AdminTable } from "@/components/admin/AdminTable";
import { Button, EmptyState, ErrorState, PageHeader, Pagination, Spinner } from "@/components/ui";
import { useAuth } from "@/context/auth";
import { useToast } from "@/context/toast";
import { usePageTitle } from "@/hooks/usePageTitle";
import { adminApi } from "@/services/api";
import { capitalise, formatDate } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

export default function UsersPage() {
  usePageTitle("Manage users");
  const { user: me } = useAuth();
  const client = useQueryClient();
  const toast = useToast();
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const users = useQuery({ queryKey: ["admin", "users", q, page], queryFn: () => adminApi.users({ q, page }), placeholderData: keepPreviousData });
  const update = useMutation({
    mutationFn: ({ id, ...data }: { id: string; is_active?: boolean; role?: "customer" | "admin" }) => adminApi.updateUser(id, data),
    onSuccess: (user) => {
      toast.success(`${user.full_name} is updated.`);
      void client.invalidateQueries({ queryKey: ["admin", "users"] });
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  return (
    <div>
      <PageHeader title="Users" />
      <AdminSearch label="Search by name or email" onSearch={(text) => { setQ(text); setPage(1); }} />
      <div className="mt-6">
        {users.isLoading ? (
          <Spinner label="Loading users" />
        ) : users.isError ? (
          <ErrorState message={errorMessage(users.error)} onRetry={() => void users.refetch()} />
        ) : users.data?.items.length ? (
          <>
            <AdminTable label="Users" head={["User", "Role", "Orders", "Joined", "Access", "Actions"]}>
              {users.data.items.map((user) => (
                <tr key={user.id}>
                  <td>
                    <span className="font-semibold">{user.full_name}</span>
                    <span className="block text-sm text-muted">
                      {user.email}
                      {!user.email_verified && ", not verified"}
                    </span>
                  </td>
                  <td>{capitalise(user.role)}</td>
                  <td className="tabular-nums">{user.order_count}</td>
                  <td>{formatDate(user.created_at)}</td>
                  <td>{user.is_active ? "Active" : "Deactivated"}</td>
                  <td className="whitespace-nowrap">
                    {user.id === me?.id ? (
                      <span className="text-muted">This is you</span>
                    ) : (
                      <>
                        <Button variant="quiet" size="sm" disabled={update.isPending} onClick={() => update.mutate({ id: user.id, role: user.role === "admin" ? "customer" : "admin" })}>
                          {user.role === "admin" ? "Remove admin" : "Make admin"}
                        </Button>
                        <Button variant="quiet" size="sm" disabled={update.isPending} onClick={() => update.mutate({ id: user.id, is_active: !user.is_active })}>
                          {user.is_active ? "Deactivate" : "Activate"}
                        </Button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </AdminTable>
            <Pagination page={users.data.page} pages={users.data.pages} onChange={setPage} />
          </>
        ) : (
          <EmptyState icon={Users} title="No users found">Try part of a name or email.</EmptyState>
        )}
      </div>
    </div>
  );
}
