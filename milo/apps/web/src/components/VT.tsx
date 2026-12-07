'use client';
// Shared-element transition (the card photo grows into the listing page). Next.js runs React's
// experimental build when experimental.viewTransition is on, where the component is still prefixed
// "unstable_". Without it, the child simply renders as is.
import * as R from 'react';

const lib = R as unknown as Record<string, unknown>;
const Impl = (['unstable_ViewTransition', 'ViewTransition'].map(k => lib[k]).find(Boolean)) as R.ElementType | undefined;

export default function VT({ name, children }: { name: string; children: R.ReactElement }) {
  return Impl ? R.createElement(Impl, { name }, children) : children;
}
