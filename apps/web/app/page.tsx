import { EntryScreen } from "./entry-screen";

export default async function HomePage({
  searchParams,
}: {
  searchParams?: Promise<{ auth_error?: string }>;
}) {
  const params = searchParams ? await searchParams : {};
  const loginFailed = params.auth_error === "login_failed";
  return <EntryScreen loginFailed={loginFailed} />;
}
