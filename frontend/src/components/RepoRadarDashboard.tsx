"use client";

import Link from "next/link";
import { useMemo, useRef, useState } from "react";
import type { FormEvent } from "react";

import { getOwnerRepositories, getRepositoryDashboard } from "@/lib/api";
import type {
  Repository,
  RepositoryDashboard as RepositoryDashboardData,
} from "@/types/github";
import { RepositoryCard } from "@/components/RepositoryCard";
import { RepositoryDashboard } from "@/components/RepositoryDashboard";

type RepositorySort = "updated" | "name";
type ArchiveFilter = "all" | "active" | "archived";

export function RepoRadarDashboard() {
  const [query, setQuery] = useState("");
  const [owner, setOwner] = useState("");
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [currentPage, setCurrentPage] = useState(1);
  const [hasNextPage, setHasNextPage] = useState(false);
  const [sort, setSort] = useState<RepositorySort>("updated");
  const [archiveFilter, setArchiveFilter] = useState<ArchiveFilter>("all");
  const [languageFilter, setLanguageFilter] = useState("all");
  const [selectedRepository, setSelectedRepository] = useState<Repository | null>(null);
  const [dashboard, setDashboard] = useState<RepositoryDashboardData | null>(null);
  const [isSearching, setIsSearching] = useState(false);
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const [isLoadingDashboard, setIsLoadingDashboard] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);
  const listRequestId = useRef(0);
  const dashboardRequestId = useRef(0);

  const visibleRepositories = useMemo(() => {
    const filtered = repositories.filter((repository) => {
      if (archiveFilter === "active" && repository.archived) return false;
      if (archiveFilter === "archived" && !repository.archived) return false;
      if (languageFilter !== "all" && repository.language !== languageFilter) return false;
      return true;
    });

    return [...filtered].sort((first, second) => {
      if (sort === "name") return first.name.localeCompare(second.name);
      return new Date(second.updated_at).valueOf() - new Date(first.updated_at).valueOf();
    });
  }, [archiveFilter, languageFilter, repositories, sort]);

  const languages = useMemo(
    () =>
      [
        ...new Set(
          repositories
            .map((repository) => repository.language)
            .filter((language): language is string => language !== null),
        ),
      ].sort((first, second) => first.localeCompare(second)),
    [repositories],
  );

  async function searchRepositories(
    searchOwner: string,
    selectedSort: RepositorySort,
  ): Promise<void> {
    const requestId = ++listRequestId.current;
    dashboardRequestId.current += 1;
    const ownerChanged = searchOwner !== owner;
    setOwner(searchOwner);
    setRepositories([]);
    setSelectedRepository(null);
    setDashboard(null);
    setDetailError(null);
    setIsLoadingDashboard(false);
    setIsLoadingMore(false);
    setCurrentPage(1);
    setHasNextPage(false);
    if (ownerChanged) {
      setArchiveFilter("all");
      setLanguageFilter("all");
    }
    setError(null);
    setIsSearching(true);
    try {
      const result = await getOwnerRepositories(searchOwner, 1, selectedSort);
      if (requestId !== listRequestId.current) return;
      setRepositories(result.items);
      setCurrentPage(result.page);
      setHasNextPage(result.has_next);
    } catch (requestError) {
      if (requestId === listRequestId.current) setError(errorMessage(requestError));
    } finally {
      if (requestId === listRequestId.current) setIsSearching(false);
    }
  }

  async function handleSearch(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const normalizedOwner = query.trim().replace(/^@/, "");
    if (!normalizedOwner) return;
    await searchRepositories(normalizedOwner, sort);
  }

  async function handleSortChange(value: RepositorySort): Promise<void> {
    setSort(value);
    if (owner) await searchRepositories(owner, value);
  }

  async function loadMore(): Promise<void> {
    if (!owner || !hasNextPage || isLoadingMore) return;
    const requestId = listRequestId.current;
    const nextPage = currentPage + 1;
    setIsLoadingMore(true);
    setError(null);
    try {
      const result = await getOwnerRepositories(owner, nextPage, sort);
      if (requestId !== listRequestId.current) return;
      setRepositories((current) => [...current, ...result.items]);
      setCurrentPage(result.page);
      setHasNextPage(result.has_next);
    } catch (requestError) {
      if (requestId === listRequestId.current) setError(errorMessage(requestError));
    } finally {
      if (requestId === listRequestId.current) setIsLoadingMore(false);
    }
  }

  async function selectRepository(repository: Repository): Promise<void> {
    const requestId = ++dashboardRequestId.current;
    setSelectedRepository(repository);
    setDashboard(null);
    setError(null);
    setDetailError(null);
    setIsLoadingDashboard(true);
    try {
      const result = await getRepositoryDashboard(
        repository.owner?.login || owner,
        repository.name,
      );
      if (requestId !== dashboardRequestId.current) return;
      setDashboard(result);
    } catch (requestError) {
      if (requestId === dashboardRequestId.current) {
        setDetailError(errorMessage(requestError));
      }
    } finally {
      if (requestId === dashboardRequestId.current) setIsLoadingDashboard(false);
    }
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <Link className="brand" href="/" aria-label="RepoRadar home">
          <span className="brand-mark" aria-hidden="true">
            <span />
          </span>
          <span>repo<span className="brand-accent">radar</span></span>
        </Link>
        <span className="topbar-caption">GitHub repository intelligence</span>
        <a
          className="topbar-link"
          href="https://github.com"
          target="_blank"
          rel="noreferrer"
        >
          GitHub <span aria-hidden="true">↗</span>
        </a>
      </header>

      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow"><span className="live-dot" /> LIVE FROM GITHUB</p>
          <h1>See the signal<br />in your repositories.</h1>
          <p className="hero-description">
            A clearer view of project health, activity, and the people moving work forward.
          </p>
        </div>
        <form className="search-form" onSubmit={handleSearch}>
          <label htmlFor="owner-search">Explore a GitHub user or organization</label>
          <div className="search-control">
            <span className="search-prefix" aria-hidden="true">@</span>
            <input
              id="owner-search"
              name="owner"
              autoComplete="off"
              placeholder="username or organization"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              aria-describedby={error ? "search-error" : undefined}
            />
            <button type="submit" disabled={isSearching || !query.trim()}>
              {isSearching ? "Searching..." : "Explore"}
              {!isSearching && <span aria-hidden="true">→</span>}
            </button>
          </div>
          <p className="search-hint">Public repositories · no sign-in required</p>
        </form>
      </section>

      {error && (
        <div className="error-banner" id="search-error" role="alert">
          <span className="error-icon" aria-hidden="true">!</span>
          <span>{error}</span>
          <button type="button" onClick={() => setError(null)} aria-label="Dismiss error">
            ×
          </button>
        </div>
      )}

      <section className="workspace" aria-label="Repository explorer">
        <div className="repository-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">DISCOVERY</p>
              <h2>{owner ? `${owner}'s repositories` : "Find a project"}</h2>
            </div>
            {repositories.length > 0 && (
              <span className="result-count">{repositories.length} loaded</span>
            )}
          </div>

          {owner && repositories.length > 0 && (
            <div className="list-controls">
              <label>
                <span className="sr-only">Sort repositories</span>
                <select
                  value={sort}
                  onChange={(event) =>
                    void handleSortChange(event.target.value as RepositorySort)
                  }
                  aria-label="Sort repositories"
                >
                  <option value="updated">Recently updated</option>
                  <option value="name">Name A–Z</option>
                </select>
              </label>
              <label>
                <span className="sr-only">Filter archived repositories</span>
                <select
                  value={archiveFilter}
                  onChange={(event) =>
                    setArchiveFilter(event.target.value as ArchiveFilter)
                  }
                  aria-label="Filter archived repositories"
                >
                  <option value="all">All projects</option>
                  <option value="active">Active only</option>
                  <option value="archived">Archived only</option>
                </select>
              </label>
              <label>
                <span className="sr-only">Filter by language</span>
                <select
                  value={languageFilter}
                  onChange={(event) => setLanguageFilter(event.target.value)}
                  aria-label="Filter by language"
                >
                  <option value="all">All languages</option>
                  {languages.map((language) => (
                    <option key={language} value={language ?? ""}>
                      {language}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          )}

          {isSearching ? (
            <div className="loading-state" role="status">
              <span className="spinner" />
              <span>Fetching public repositories...</span>
            </div>
          ) : owner && visibleRepositories.length === 0 ? (
            <div className="empty-state compact-empty">
              <span className="empty-mark" aria-hidden="true">⌕</span>
              <h3>{error ? "Repositories unavailable" : "No repositories found"}</h3>
              <p>
                {error
                  ? "See the message above or try the search again."
                  : "Try another GitHub username or organization."}
              </p>
            </div>
          ) : owner ? (
            <>
              <div className="repository-list">
                {visibleRepositories.map((repository) => (
                  <RepositoryCard
                    key={repository.id}
                    repository={repository}
                    selected={selectedRepository?.id === repository.id}
                    disabled={isLoadingDashboard}
                    onSelect={(item) => void selectRepository(item)}
                  />
                ))}
              </div>
              {hasNextPage && (
                <button
                  type="button"
                  className="load-more-button"
                  disabled={isLoadingMore}
                  onClick={() => void loadMore()}
                >
                  {isLoadingMore ? "Loading..." : "Load more repositories"}
                </button>
              )}
            </>
          ) : (
            <div className="empty-state">
              <span className="empty-mark" aria-hidden="true">⌕</span>
              <h3>Your next project insight is one search away.</h3>
              <p>Enter a GitHub username or organization to browse its public work.</p>
            </div>
          )}
        </div>

        <div className="dashboard-panel">
          {isLoadingDashboard && (
            <div className="loading-state dashboard-loading" role="status">
              <span className="spinner" />
              <span>Gathering repository signals...</span>
            </div>
          )}
          {!isLoadingDashboard && dashboard && (
            <RepositoryDashboard dashboard={dashboard} />
          )}
          {!isLoadingDashboard && selectedRepository && !dashboard && !detailError && (
            <div className="loading-state dashboard-loading" role="status">
              <span className="spinner" />
              <span>Loading {selectedRepository.name}...</span>
            </div>
          )}
          {!selectedRepository && (
            <div className="dashboard-placeholder">
              <div className="radar-illustration" aria-hidden="true">
                <span className="radar-ring ring-one" />
                <span className="radar-ring ring-two" />
                <span className="radar-ring ring-three" />
                <span className="radar-sweep" />
                <span className="radar-center" />
              </div>
              <p className="eyebrow">PROJECT HEALTH</p>
              <h2>Choose a repository<br />to see what&apos;s happening.</h2>
              <p className="placeholder-copy">
                Activity, releases, issues, and workflow status in one focused view.
              </p>
            </div>
          )}
          {selectedRepository && !isLoadingDashboard && !dashboard && detailError && (
            <div className="empty-state dashboard-error">
              <span className="empty-mark" aria-hidden="true">!</span>
              <h3>Could not load this repository</h3>
              <p>{detailError}</p>
              <button
                type="button"
                className="load-more-button"
                onClick={() => void selectRepository(selectedRepository)}
              >
                Try again
              </button>
            </div>
          )}
        </div>
      </section>

      <footer className="footer">
        <span>RepoRadar · Data provided by the GitHub REST API</span>
        <span>Built for developers who like to stay in the loop.</span>
      </footer>
    </main>
  );
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong. Please try again.";
}
