import type { ReactNode } from "react";

/** A titled frame around code, a JSON tree, a data table or a chart. */
export function Block({
  title,
  actions,
  className,
  children,
  ...rest
}: {
  title: ReactNode;
  actions?: ReactNode;
  className?: string;
  children: ReactNode;
} & Omit<React.ComponentProps<"figure">, "title">) {
  return (
    <figure className={className ? `block ${className}` : "block"} {...rest}>
      <figcaption>
        <span className="block-title">{title}</span>
        {actions}
      </figcaption>
      {children}
    </figure>
  );
}
