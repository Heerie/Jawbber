import { CompanyTable } from "../components/CompanyTable";
import { Progress } from "../components/Progress";
import { ResumeProfile } from "../components/ResumeProfile";
import { SearchForm } from "../components/SearchForm";
import { useDashboard, useProfile, useSettings } from "../hooks";

export function CompaniesPage() {
  const data = useDashboard();
  const profile = useProfile();
  const settings = useSettings().data;
  if (!data || !settings || profile.isPending) return null;
  return (
    <>
      <ResumeProfile profile={profile.data ?? null} hasResume={settings.setup.resume} />
      <SearchForm
        // A new reading of the resume brings new suggestions.
        key={profile.data?.roles.join()}
        lastSearch={data.last_search}
        suggestions={profile.data?.roles ?? []}
      />
      {data.companies.length > 0 && (
        <>
          <Progress companies={data.companies} />
          <CompanyTable companies={data.companies} />
        </>
      )}
    </>
  );
}
