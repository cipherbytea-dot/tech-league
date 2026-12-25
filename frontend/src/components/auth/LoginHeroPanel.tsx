import Link from "next/link";

import { IconArrowRight } from "@/components/icons";

export function LoginHeroPanel() {
  return (
    <div className="relative hidden flex-col justify-center bg-primary pl-14 pr-10 py-12 text-on-primary [clip-path:polygon(7%_0,100%_0,100%_100%,0_100%)] lg:flex">
      <h2 className="font-serif text-[34px] font-bold uppercase leading-[38px] tracking-[-0.5px]">
        Halo, Peneliti!
      </h2>
      <p className="mt-3 max-w-[290px] text-[13px] leading-[21px] text-on-primary-container">
        Daftarkan akun institusi Anda untuk memeriksa format proposal dan
        memverifikasi daftar pustaka secara otomatis.
      </p>
      <Link
        className="mt-6 inline-flex items-center gap-2 self-start rounded-full border border-on-primary/80 px-5 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
        href="/daftar"
      >
        Buat Akun
        <IconArrowRight className="size-4" />
      </Link>
    </div>
  );
}
