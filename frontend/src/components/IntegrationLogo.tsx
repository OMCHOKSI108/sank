import Image from "next/image";

type IntegrationLogoProps = {
  name: string;
  src: string;
};

export function IntegrationLogo({ name, src }: IntegrationLogoProps) {
  return (
    <span className="flex items-center gap-2 rounded-full border border-[var(--line)] bg-white px-3 py-2 text-xs text-[var(--muted)]">
      <Image src={src} alt="" width={18} height={18} />
      {name}
    </span>
  );
}
