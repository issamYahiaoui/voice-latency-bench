import { Block } from "./block";
import { CopyButton } from "./copy-button";

type Json = string | number | boolean | null | Json[] | { [key: string]: Json };

function Label({ name }: { name: string | number | undefined }) {
  if (name === undefined) return null;
  return (
    <>
      <span className={typeof name === "number" ? "meta" : "t-key"}>{String(name)}</span>
      {": "}
    </>
  );
}

function Branch({ value, name, depth }: { value: Json; name?: string | number; depth: number }) {
  if (value === null || typeof value !== "object") {
    return (
      <div>
        <Label name={name} />
        <span className={typeof value === "string" ? "t-text" : undefined}>
          {JSON.stringify(value)}
        </span>
      </div>
    );
  }
  const list = Array.isArray(value);
  const entries: [string | number, Json][] = list ? [...value.entries()] : Object.entries(value);
  if (entries.length === 0) {
    return (
      <div>
        <Label name={name} />
        {list ? "[]" : "{}"}
      </div>
    );
  }
  const size = `${entries.length} ${list ? "item" : "key"}${entries.length === 1 ? "" : "s"}`;
  return (
    <details open={depth < 2}>
      <summary>
        <Label name={name} />
        <span className="meta">{list ? `[ ${size} ]` : `{ ${size} }`}</span>
      </summary>
      <ul>
        {entries.map(([key, item]) => (
          <li key={key}>
            <Branch value={item} name={key} depth={depth + 1} />
          </li>
        ))}
      </ul>
    </details>
  );
}

/** JSON shown as a folding tree, the first two levels open, with a copy button. */
export function JsonBlock({ title, value }: { title: string; value: unknown }) {
  const json = JSON.parse(JSON.stringify(value)) as Json;
  return (
    <Block title={title} actions={<CopyButton text={JSON.stringify(json, null, 2)} />}>
      <div className="tree" tabIndex={0} role="group" aria-label="JSON">
        <Branch value={json} depth={0} />
      </div>
    </Block>
  );
}
