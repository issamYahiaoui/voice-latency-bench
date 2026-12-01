"use client";

import { useState } from "react";

import { BreakdownBars } from "@/components/breakdown-bars";
import { GroupsTable } from "@/components/groups-table";
import { OverheadBars } from "@/components/overhead-bars";
import { Section } from "@/components/section";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { WerTable } from "@/components/wer-table";
import {
  breakdownScale,
  filterByLanguage,
  languagesOf,
  overheadScale,
  type LanguageFilter,
} from "@/lib/latency";
import type { GroupResult, OverheadResult, WerResult } from "@/lib/results";

export function ResultsView({
  groups,
  overhead,
  wer,
}: {
  groups: GroupResult[];
  overhead: OverheadResult[];
  wer: WerResult[];
}) {
  const [language, setLanguage] = useState<LanguageFilter>("all");
  const languages = languagesOf([...groups, ...overhead, ...wer]);
  // Scales come from the unfiltered data so bars keep their length when the filter changes.
  const barScale = breakdownScale(groups);
  const overheadMax = overheadScale(overhead);

  return (
    <div className="flex min-w-0 flex-col gap-6">
      <div className="flex flex-wrap items-center gap-3">
        <span id="language-filter-label" className="text-sm text-muted-foreground">
          Language
        </span>
        <ToggleGroup
          type="single"
          variant="outline"
          size="sm"
          value={language}
          onValueChange={(value) => value && setLanguage(value)}
          aria-labelledby="language-filter-label"
        >
          {["all", ...languages].map((l) => (
            <ToggleGroupItem key={l} value={l} className="px-4 data-[state=on]:text-amber">
              {l}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
      </div>

      <Section
        id="latency"
        title="Latency per stage"
        description="Milliseconds from end of user speech, p50 and p95. Glue is time to first audio not spent waiting on a provider."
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

      {wer.length > 0 ? (
        <Section id="wer" title="Word error rate" description="Per STT provider and language.">
          <WerTable rows={filterByLanguage(wer, language)} />
        </Section>
      ) : null}
    </div>
  );
}
