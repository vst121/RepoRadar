export type GitHubUser = {
  login: string;
  avatar_url?: string | null;
  html_url: string;
  type?: string | null;
};

export type Repository = {
  id: number;
  name: string;
  full_name: string;
  description: string | null;
  html_url: string;
  language: string | null;
  stargazers_count: number;
  forks_count: number;
  open_issues_count: number;
  updated_at: string;
  archived: boolean;
  default_branch: string | null;
  private: boolean;
  owner: GitHubUser | null;
};

export type RepositoryPage = {
  items: Repository[];
  page: number;
  per_page: number;
  has_next: boolean;
};

export type Contributor = {
  login: string | null;
  avatar_url: string | null;
  html_url: string | null;
  contributions: number;
};

export type Commit = {
  sha: string;
  html_url: string;
  commit: {
    message: string;
    author: {
      name: string | null;
      email: string | null;
      date: string | null;
    } | null;
  };
  author: GitHubUser | null;
};

export type Label = {
  name: string;
  color: string | null;
};

export type Issue = {
  number: number;
  title: string;
  state: string;
  html_url: string;
  created_at: string;
  updated_at: string;
  closed_at: string | null;
  labels: Label[];
  assignees: GitHubUser[];
  user: GitHubUser | null;
};

export type PullRequest = Issue & {
  merged_at: string | null;
  draft: boolean;
  requested_reviewers: GitHubUser[];
};

export type Release = {
  id: number;
  tag_name: string;
  name: string | null;
  html_url: string;
  body: string | null;
  published_at: string | null;
  draft: boolean;
  prerelease: boolean;
};

export type WorkflowRun = {
  id: number;
  name: string | null;
  display_title: string | null;
  status: string;
  conclusion: string | null;
  head_branch: string;
  html_url: string;
  created_at: string;
  updated_at: string;
  run_started_at: string | null;
  workflow_id: number | null;
};

export type RepositoryDashboard = {
  repository: Repository;
  contributors: Contributor[];
  commits: Commit[];
  latest_release: Release | null;
  releases: Release[];
  open_issues: Issue[];
  closed_issues: Issue[];
  open_pull_requests: PullRequest[];
  merged_pull_requests: PullRequest[];
  workflow_runs: WorkflowRun[];
  unavailable_sections: string[];
};
