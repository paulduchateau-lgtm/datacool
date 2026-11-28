import type { ButtonHTMLAttributes, ReactNode } from "react";

export function Button({ variant = "secondary", className = "", ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "link" }) {
  const styles = {
    primary: "bg-ink text-surface hover:bg-ink/90 px-4 py-2.5 rounded-md font-medium",
    secondary: "border border-rule-strong bg-surface hover:bg-surface-2 px-4 py-2.5 rounded-md font-medium",
    link: "text-accent font-medium hover:underline",
  }[variant];
  return <button {...props} className={`${styles} disabled:opacity-50 ${className}`} />;
}

export function Title({ children }: { children: ReactNode }) {
  return <h1 className="font-doc text-[32px] leading-tight tracking-[-0.015em] mb-4">{children}</h1>;
}

export function Card({ children }: { children: ReactNode }) {
  return <div className="rounded-md border border-rule divide-y divide-rule">{children}</div>;
}

export function Mono({ children }: { children: ReactNode }) {
  return <span className="font-mono text-[14px]">{children}</span>;
}

export function Disclaimer() {
  return (
    <p className="mt-10 text-[13px] text-ink-3 max-w-[620px]">
      Datacool remplace les informations détectées par des jetons et vérifie le résultat. Une vérification automatique
      n'est pas une preuve d'anonymisation : la pseudonymisation reste réversible et ne garantit pas la conformité RGPD.
    </p>
  );
}

export function ErrorLine({ error }: { error: string | null }) {
  return error ? <p className="text-block text-[14px] mt-3">{error}</p> : null;
}
