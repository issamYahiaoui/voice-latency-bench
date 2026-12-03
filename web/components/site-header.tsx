import Link from "next/link";

import { ThemeButton } from "./theme-button";

export const REPO_URL = "https://github.com/issamYahiaoui/voice-latency-bench";
export const ALL_PROJECTS_URL = "https://agent-stack.mr-issam-yahiaoui.workers.dev";

export function SiteHeader() {
  return (
    <header className="top">
      <div className="wrap">
        <Link href="/" className="brand">
          voice-latency-bench
        </Link>
        <nav aria-label="Site">
          <a href={ALL_PROJECTS_URL} data-keep="">
            All projects
          </a>
          <a href={REPO_URL} data-keep="">
            GitHub
          </a>
        </nav>
        <ThemeButton />
      </div>
    </header>
  );
}
