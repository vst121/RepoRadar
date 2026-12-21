import type {
  Commit,
  Issue,
  PullRequest,
  RepositoryDashboard as RepositoryDashboardData,
} from "@/types/github";
import type { ReactNode } from "react";

type RepositoryDashboardProps = {
  dashboard: RepositoryDashboardData;
};

const dateFormatter = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium",
});

function formatDate(value: string | null | undefined): string {
  if (!value) return "Date unavailable";
  const date = new Date(value);
  return Number.isNaN(date.valueOf()) ? "Date unavailable" : dateFormatter.format(date);
}

function commitAuthor(commit: Commit): string {
  return commit.author?.login || commit.commit.author?.name || "Unknown author";
}

function ItemList({
  items,
  emptyMessage,
  renderItem,
}: {
  items: Issue[] | PullRequest[];
  emptyMessage: string;
  renderItem: (item: Issue | PullRequest) => ReactNode;
}) {
  if (!items.length) return <p className="section-empty">{emptyMessage}</p>;
  return <ul className="activity-list">{items.map(renderItem)}</ul>;
}

export function RepositoryDashboard({ dashboard }: RepositoryDashboardProps) {
  const { repository } = dashboard;
  const unavailable = new Set(dashboard.unavailable_sections);

  return (
    <section className="details-panel" aria-label={`${repository.full_name} dashboard`}>
      <div className="details-heading">
        <div>
          <p className="eyebrow">Repository overview</p>
          <h2>
            {repository.full_name}{" "}
            <span className="tag tag-muted">
              {repository.private ? "Private" : "Public"}
            </span>
          </h2>
        </div>
        <a
          className="external-link"
          href={repository.html_url}
          target="_blank"
          rel="noreferrer"
        >
          View on GitHub <span aria-hidden="true">↗</span>
        </a>
      </div>
      <p className="details-description">
        {repository.description || "This repository has no description."}
      </p>

      <div className="metric-grid">
        <Metric label="Stars" value={repository.stargazers_count.toLocaleString()} />
        <Metric label="Forks" value={repository.forks_count.toLocaleString()} />
        <Metric label="Open issues" value={repository.open_issues_count.toLocaleString()} />
        <Metric label="Default branch" value={repository.default_branch || "Not set"} />
      </div>

      {dashboard.unavailable_sections.length > 0 && (
        <p className="availability-note" role="status">
          Some GitHub data is unavailable for this repository:{" "}
          {dashboard.unavailable_sections.map(formatSectionName).join(", ")}.
        </p>
      )}

      <div className="details-grid">
        <section className="data-section">
          <SectionHeading title="Recent commits" />
          {unavailable.has("commits") ? (
            <UnavailableNote />
          ) : dashboard.commits.length ? (
            <ul className="activity-list">
              {dashboard.commits.slice(0, 5).map((commit) => (
                <li className="activity-item" key={commit.sha}>
                  <a
                    className="activity-title"
                    href={commit.html_url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    {commit.commit.message.split("\n")[0]}
                  </a>
                  <span className="activity-meta">
                    {commitAuthor(commit)} · {formatDate(commit.commit.author?.date)}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyNote>No recent commits found.</EmptyNote>
          )}
        </section>

        <section className="data-section">
          <SectionHeading title="Top contributors" />
          {unavailable.has("contributors") ? (
            <UnavailableNote />
          ) : dashboard.contributors.length ? (
            <ul className="contributor-list">
              {dashboard.contributors.slice(0, 5).map((contributor, index) => (
                <li className="contributor-item" key={contributor.login || `anonymous-${index}`}>
                  <span className="contributor-avatar" aria-hidden="true">
                    {(contributor.login || "A").slice(0, 1).toUpperCase()}
                  </span>
                  {contributor.html_url && contributor.login ? (
                    <a href={contributor.html_url} target="_blank" rel="noreferrer">
                      {contributor.login}
                    </a>
                  ) : (
                    <span>Anonymous contributor</span>
                  )}
                  <span className="contribution-count">
                    {contributor.contributions.toLocaleString()}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyNote>No contributors found.</EmptyNote>
          )}
        </section>

        <section className="data-section">
          <SectionHeading title="Recent open issues" />
          {unavailable.has("open_issues") ? (
            <UnavailableNote />
          ) : (
            <ItemList
              items={dashboard.open_issues}
              emptyMessage="No open issues."
              renderItem={(issue) => <IssueItem item={issue} key={issue.number} />}
            />
          )}
          {dashboard.closed_issues.length > 0 && !unavailable.has("closed_issues") && (
            <details className="secondary-activity">
              <summary>{dashboard.closed_issues.length} recently closed</summary>
              <ItemList
                items={dashboard.closed_issues}
                emptyMessage="No recently closed issues."
                renderItem={(issue) => <IssueItem item={issue} key={issue.number} />}
              />
            </details>
          )}
        </section>

        <section className="data-section">
          <SectionHeading
            title="Recent open pull requests"
          />
          {unavailable.has("open_pull_requests") ? (
            <UnavailableNote />
          ) : (
            <ItemList
              items={dashboard.open_pull_requests}
              emptyMessage="No open pull requests."
              renderItem={(pullRequest) => (
                <IssueItem item={pullRequest} key={pullRequest.number} />
              )}
            />
          )}
          {dashboard.merged_pull_requests.length > 0 &&
            !unavailable.has("merged_pull_requests") && (
              <details className="secondary-activity">
                <summary>{dashboard.merged_pull_requests.length} recently merged</summary>
                <ItemList
                  items={dashboard.merged_pull_requests}
                  emptyMessage="No recently merged pull requests."
                  renderItem={(pullRequest) => (
                    <IssueItem item={pullRequest} key={pullRequest.number} />
                  )}
                />
              </details>
            )}
        </section>

        <section className="data-section">
          <SectionHeading title="Recent releases" />
          {unavailable.has("releases") ? (
            <UnavailableNote />
          ) : dashboard.latest_release ? (
            <div className="release-card">
              <a
                className="activity-title"
                href={dashboard.latest_release.html_url}
                target="_blank"
                rel="noreferrer"
              >
                {dashboard.latest_release.name || dashboard.latest_release.tag_name}
              </a>
              <span className="activity-meta">
                {dashboard.latest_release.tag_name} ·{" "}
                {formatDate(dashboard.latest_release.published_at)}
              </span>
              {dashboard.latest_release.body && (
                <p className="release-notes">
                  {dashboard.latest_release.body.slice(0, 220)}
                  {dashboard.latest_release.body.length > 220 ? "..." : ""}
                </p>
              )}
            </div>
          ) : (
            <EmptyNote>No releases published.</EmptyNote>
          )}
          {dashboard.releases.length > 1 && !unavailable.has("releases") && (
            <details className="secondary-activity">
              <summary>{dashboard.releases.length - 1} more releases</summary>
              <ul className="activity-list">
                {dashboard.releases.slice(1).map((release) => (
                  <li className="activity-item" key={release.id}>
                    <a
                      className="activity-title"
                      href={release.html_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {release.name || release.tag_name}
                    </a>
                    <span className="activity-meta">
                      {release.tag_name} · {formatDate(release.published_at)}
                    </span>
                  </li>
                ))}
              </ul>
            </details>
          )}
        </section>

        <section className="data-section">
          <SectionHeading title="Recent GitHub Actions" />
          {unavailable.has("workflow_runs") ? (
            <UnavailableNote />
          ) : dashboard.workflow_runs.length ? (
            <ul className="activity-list">
              {dashboard.workflow_runs.slice(0, 5).map((run) => (
                <li className="activity-item" key={run.id}>
                  <a
                    className="activity-title"
                    href={run.html_url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    {run.name || run.display_title || "Workflow run"}
                  </a>
                  <span className="activity-meta">
                    <span className={`workflow-state state-${run.conclusion || run.status}`}>
                      {run.conclusion || run.status.replaceAll("_", " ")}
                    </span>
                    {" · "}
                    {run.head_branch} · {formatDate(run.created_at)}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyNote>No recent workflow runs.</EmptyNote>
          )}
        </section>
      </div>
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric-card">
      <span className="metric-value">{value}</span>
      <span className="metric-label">{label}</span>
    </div>
  );
}

function SectionHeading({ title }: { title: string }) {
  return (
    <div className="section-heading">
      <h3>{title}</h3>
    </div>
  );
}

function EmptyNote({ children }: { children: ReactNode }) {
  return <p className="section-empty">{children}</p>;
}

function UnavailableNote() {
  return (
    <p className="section-empty">
      GitHub did not provide this data. It may require additional permissions.
    </p>
  );
}

function IssueItem({ item }: { item: Issue | PullRequest }) {
  const pullRequestData = "merged_at" in item ? item : null;
  const reviewers =
    pullRequestData?.requested_reviewers.map((reviewer) => reviewer.login).join(", ") || "";
  const assignees = item.assignees.map((assignee) => assignee.login).join(", ");
  return (
    <li className="activity-item">
      <a className="activity-title" href={item.html_url} target="_blank" rel="noreferrer">
        <span className="issue-number">#{item.number}</span> {item.title}
      </a>
      <span className="activity-meta">
        {item.user?.login || "Unknown author"} · created {formatDate(item.created_at)} · updated{" "}
        {formatDate(item.updated_at)}
        {assignees && ` · assigned to ${assignees}`}
        {item.labels.length > 0 && ` · ${item.labels.map((label) => label.name).join(", ")}`}
        {pullRequestData &&
          ` · ${pullRequestData.draft ? "Draft" : reviewers ? `Review requested: ${reviewers}` : "No reviewer requested"}`}
        {pullRequestData?.merged_at &&
          ` · merged ${formatDate(pullRequestData.merged_at)}`}
      </span>
    </li>
  );
}

function formatSectionName(value: string): string {
  return value.replaceAll("_", " ");
}
