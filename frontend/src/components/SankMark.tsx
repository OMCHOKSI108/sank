import Image from "next/image";

type SankMarkProps = {
  size?: number;
};

export function SankMark({ size = 44 }: SankMarkProps) {
  return <Image src="/logo.png" alt="Sank" width={size} height={size} priority />;
}
