import Image from "next/image";

interface OryoLogoProps {
  size?: number;
  className?: string;
}

export function OryoLogo({ size = 28, className = "" }: OryoLogoProps) {
  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center overflow-hidden rounded border border-border bg-background/80 p-0.5 ${className}`}
      style={{ width: size, height: size }}
    >
      <Image
        src="/logo-oryo.png"
        alt="Oryo"
        width={size}
        height={size}
        className="h-full w-full object-contain"
        priority
      />
    </span>
  );
}
