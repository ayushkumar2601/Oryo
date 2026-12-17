import type * as React from "react";
import Image from "next/image";

interface AuthPageShellProps {
  children: React.ReactNode;
}

/** Full-bleed sky-blue halftone illustration backdrop with a right-aligned auth box. */
export function AuthPageShell({ children }: AuthPageShellProps) {
  return (
    <main className="relative min-h-screen w-full overflow-hidden bg-[#9cc2e5]">
      <Image
        src="/halftone-lap-signup.jpeg"
        alt=""
        aria-hidden="true"
        fill
        priority
        sizes="100vw"
        className="pointer-events-none select-none object-cover object-left-bottom"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[#9cc2e5]/40 backdrop-blur-[1px] lg:hidden"
      />
      <div className="relative z-10 mx-auto flex min-h-screen w-full max-w-[1440px] items-center justify-center p-5 sm:p-10 lg:justify-end lg:pr-14 xl:pr-24">
        {children}
      </div>
    </main>
  );
}
