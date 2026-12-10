"use client";

import { useState } from "react";

import { BreakdownBars } from "@/components/breakdown-bars";
import { Choice } from "@/components/choice";
import { GroupsTable } from "@/components/groups-table";
import { HistoryChart } from "@/components/history-chart";
import { HistoryTable } from "@/components/history-table";
import { OverheadBars } from "@/components/overhead-bars";
import { ResourceTable } from "@/components/resource-table";
import { Section } from "@/components/section";
import { StopTable } from "@/components/stop-table";
import { SweepTable } from "@/components/sweep-table";
import { WerTable } from "@/components/wer-table";
import {
  atLevel,
  baseLevel,
  breakdownScale,
  concurrencyLevels,
  filterByLanguage,
  languagesOf,
  overheadScale,
  sweepRows,
  type LanguageFilter,
} from "@/lib/latency";
import type { ReleaseSummary } from "@/lib/history";
import type { GroupResult, OverheadResult, WerResult } from "@/lib/results";

export function ResultsView({
  groups: allGroups,
  overhead: allOverhead,
  wer,
  bargeInAfterMs,
  releases,
}: {
  groups: GroupResult[];
  overhead: OverheadResult[];
  wer: WerResult[];
  bargeInAfterMs: number;
  releases: ReleaseSummary[];
}) {
  const [language, setLanguage] = useState<LanguageFilter>("all");
  // Every section but the sweep describes the lowest concurrency level.
  const levels = concurrencyLevels(allGroups);
  const level = baseLevel(allGroups);
  const groups = atLevel(allGroups, level);
  const overhead = atLevel(allOverhead, level);
  const atLevelNote =
    levels.length > 1 ? ` At ${level} concurrent session${level === 1 ? "" : "s"}.` : "";
  const languages = languagesOf([
    ...groups,
    ...overhead,
    ...wer,
    ...releases.flatMap((r) => r.points),
  ]);
  const historyLanguages = language === "all" ? languages : [language];
  // Scales come from the unfiltered data so bars keep their length when the filter changes.
  const barScale = breakdownScale(groups);
  const overheadMax = overheadScale(overhead);

  return (
    <>
      <div className="filter-bar">
        <Choice
          label="Language"
          value={language}
          options={["all", ...languages].map((l) => ({ value: l, label: l }))}
          onChange={setLanguage}
        />
      </div>

      <Section
        id="latency"
        title="Latency per stage"
        description={`Milliseconds from end of user speech, p50 and p95. Glue is time to first audio not spent waiting on a provider.${atLevelNote}`}
      >
        <GroupsTable groups={filterByLanguage(groups, language)} />
      </Section>

      <Section
        id="breakdown"
        title="Where the time goes"
        description="p50 time to first audio split into consecutive segments, in milliseconds."
      >
        <BreakdownBars groups={filterByLanguage(groups, language)} scaleMs={barScale} />
      </Section>

      <Section
        id="overhead"
        title="Harness overhead"
        description="Time to first audio minus the raw baseline in the same language, in milliseconds."
      >
        <OverheadBars rows={filterByLanguage(overhead, language)} scaleMs={overheadMax} />
      </Section>

      <Section
        id="barge-in"
        title="Stopping on a barge-in"
        description={`The user talks over each reply ${bargeInAfterMs} ms after its first audio. Milliseconds from then until the harness has stopped handing the reply's audio to its output.`}
      >
        <StopTable groups={filterByLanguage(groups, language)} />
      </Section>

      {levels.length > 1 ? (
        <Section
          id="concurrency"
          title="Under concurrency"
          description="Each level runs that many sessions of a harness at once, each with its own pipeline. p50 and p95 are over every session's turns; overhead is against raw at the same level."
        >
          <SweepTable rows={sweepRows(filterByLanguage(allGroups, language), allOverhead)} />
        </Section>
      ) : null}

      {groups.some((g) => g.resources) ? (
        <Section
          id="resources"
          title="CPU and memory"
          description="What each turn costs the machine, measured with getrusage. All harnesses share one process and run in order, so peak memory only rises; growth is what each group added."
        >
          <ResourceTable groups={filterByLanguage(groups, language)} />
        </Section>
      ) : null}

      {releases.length > 0 ? (
        <Section
          id="history"
          title="Over releases"
          description="p50 time to first audio for each release since the first, measured the same way on the same kind of runner."
        >
          <div className="stack">
            {historyLanguages.map((l) => (
              <HistoryChart key={l} releases={releases} language={l} />
            ))}
            <HistoryTable
              releases={releases.map((r) => ({
                ...r,
                points: filterByLanguage(r.points, language),
              }))}
            />
          </div>
        </Section>
      ) : null}

      {wer.length > 0 ? (
        <Section id="wer" title="Word error rate" description="Per STT provider and language.">
          <WerTable rows={filterByLanguage(wer, language)} />
        </Section>
      ) : null}
    </>
  );
}
