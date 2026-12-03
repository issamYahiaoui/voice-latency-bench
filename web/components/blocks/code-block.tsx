import { highlight } from "@/lib/ink";

import { Block } from "./block";
import { CopyButton } from "./copy-button";

/** Source code with shade-only highlighting and a copy button. Rendered on the server. */
export function CodeBlock({
  title,
  lang,
  source,
}: {
  title: string;
  lang: string;
  source: string;
}) {
  return (
    <Block title={title} actions={<CopyButton text={source} />}>
      <pre tabIndex={0}>
        <code data-lang={lang}>
          {highlight(source, lang).map(([kind, text], i) =>
            kind ? (
              <span key={i} className={`t-${kind}`}>
                {text}
              </span>
            ) : (
              text
            ),
          )}
        </code>
      </pre>
    </Block>
  );
}
