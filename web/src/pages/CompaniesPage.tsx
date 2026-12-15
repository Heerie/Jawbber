import { CompanyTable } from "../components/CompanyTable";
import { Progress } from "../components/Progress";
import { SearchForm } from "../components/SearchForm";
import { useDashboard } from "../hooks";

export function CompaniesPage() {
  const data = useDashboard();
  if (!data) return null;
  return (
    <>
      <SearchForm lastSearch={data.last_search} cost={data.claude_cost} />
      {data.companies.length > 0 && (
        <>
          <Progress companies={data.companies} />
          <CompanyTable companies={data.companies} />
        </>
      )}
    </>
  );
}
