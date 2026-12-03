import type { ReactNode } from "react";

/**
 * A page section: heading, an optional one-line intro 12px below it, and the content 24px below
 * that. Sections sit 88px apart.
 */
export function Section({
  id,
  title,
  description,
  children,
}: {
  id: string;
  title: string;
  description?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section id={id} aria-labelledby={`${id}-title`} className="section">
      <div className="section-head">
        <h2 id={`${id}-title`}>{title}</h2>
        {description ? <p className="muted">{description}</p> : null}
      </div>
      <div className="section-body">{children}</div>
    </section>
  );
}
