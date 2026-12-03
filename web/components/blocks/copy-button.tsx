"use client";

import { useEffect, useRef, useState } from "react";

/** The "Copy" control in a block's title bar. */
export function CopyButton({ text }: { text: string }) {
  const [label, setLabel] = useState("Copy");
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(
    () => () => {
      if (timer.current) clearTimeout(timer.current);
    },
    [],
  );
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setLabel("Copied");
    } catch {
      setLabel("Blocked");
    }
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setLabel("Copy"), 1600);
  };
  return (
    <button type="button" className="copy" aria-live="polite" onClick={copy}>
      {label}
    </button>
  );
}
