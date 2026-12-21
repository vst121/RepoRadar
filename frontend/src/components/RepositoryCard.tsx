import type { Repository } from "@/types/github";

const dateFormatter = new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });

type RepositoryCardProps = {
  repository: Repository;
  selected: boolean;
  disabled?: boolean;
  onSelect: (repository: Repository) => void;
};

function formatUpdated(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.valueOf()) ? "Update date unavailable" : dateFormatter.format(date);
}

const numberFormatter = new Intl.NumberFormat("en", {
  notation: "compact",
  maximumFractionDigits: 1,
});

export function RepositoryCard({
  repository,
  selected,
  disabled = false,
  onSelect,
}: RepositoryCardProps) {
  return (
    <article
      className={`repository-card${selected ? " repository-card-selected" : ""}`}
    >
      <button
        type="button"
        className="repository-card-button"
        onClick={() => onSelect(repository)}
        aria-pressed={selected}
        disabled={disabled}
      >
        <span className="repository-card-topline">
          <span className="repository-name">{repository.name}</span>
          {repository.archived && <span className="tag tag-muted">Archived</span>}
        </span>
        <span className="repository-description">
          {repository.description || "No description provided."}
        </span>
        <span className="repository-card-meta">
          {repository.language && (
            <span className="language-label">
              <span className="language-dot" aria-hidden="true" />
              {repository.language}
            </span>
          )}
          <span className="repo-stat" aria-label={`${repository.stargazers_count} stars`}>
            <span aria-hidden="true">☆</span> {numberFormatter.format(repository.stargazers_count)}
          </span>
          <span className="repo-stat" aria-label={`${repository.forks_count} forks`}>
            <span aria-hidden="true">⑂</span> {numberFormatter.format(repository.forks_count)}
          </span>
          <span>{repository.open_issues_count} open issues</span>
          <span>Updated {formatUpdated(repository.updated_at)}</span>
        </span>
      </button>
      <a
        className="repository-card-link"
        href={repository.html_url}
        target="_blank"
        rel="noreferrer"
      >
        Open on GitHub <span aria-hidden="true">↗</span>
      </a>
    </article>
  );
}
