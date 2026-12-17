import Image from "next/image";

interface OryoLogoProps {
  size?: number;
  className?: string;
}

export function OryoLogo({ size = 32, className = "" }: OryoLogoProps) {
  return (
    <Image
      src="/logo-oryo.png"
      alt="Oryo"
      width={size}
      height={size}
      className={`shrink-0 object-contain ${className}`}
      style={{ width: "1.5em", height: "1.5em" }}
      priority
    />
  );
}
