// SPDX-License-Identifier: GPL-2.0-or-later
// Gerado dos recibos históricos LOCAIS. Sem admissão de runtime ou função de rede.
var data = {
  "hostArchitecture": "aarch64",
  "revisions": [
    {
      "id": "fex-89de358992ff7d14a789010f320d067866d9697d",
      "family": "fex",
      "version": "FEX 2612.1",
      "routes": [
        "i386",
        "amd64"
      ],
      "state": "catalog-only",
      "origin": "https://github.com/FEX-Emu/FEX",
      "sourceCommit": "89de358992ff7d14a789010f320d067866d9697d",
      "sourceTree": "19195180c141bbee5e7e8c2bf605b34323c859b3",
      "sourceBytesObserved": 10925566,
      "embedded": null,
      "dependencies": [
        "CPU e interfaces gráficas compatíveis com a versão",
        "Rootfs Ubuntu 24.04",
        "Pacote ARM64 e cadeia de ABI aprovados para a instalação"
      ],
      "artifacts": [
        {
          "name": "Ubuntu_24_04.sqsh",
          "origin": "https://rootfs.fex-emu.gg/Ubuntu_24_04/2026-08-11/Ubuntu_24_04.sqsh",
          "architecture": "x86/x64 guest",
          "bytes": 525615104,
          "expandedBytes": null,
          "sha256": "2854b06d3ff1b8f6e526135bfb6dd5b7b30ab3ab73e79ae933a3d9fed959a178",
          "hashOrigin": "measured; publisher XXH3=3517e0e5ea25a473",
          "state": "bytes-verified",
          "custody": "historical-remote",
          "independentSignature": "pending"
        }
      ],
      "minStagingBytes": null,
      "note": "Fontes selecionadas e rootfs têm custódia anterior. Há prova EGL i386 apenas na VM; não comprovam instalação ou admissão do pacote no Rosemary."
    },
    {
      "id": "cachyos-11.0-20261204-slr-arm64",
      "family": "proton",
      "version": "Proton CachyOS 11.0 · 2026-12-04 (ARM64/SLR)",
      "routes": [
        "win32",
        "win64"
      ],
      "state": "bytes-verified",
      "origin": "https://github.com/CachyOS/proton-cachyos",
      "sourceCommit": "e4b9e4a2085d61d6178b0e14016d758e222f70a4",
      "sourceTree": null,
      "sourceBytesObserved": null,
      "embedded": {
        "wine": "deb9b85fce70bf6198128499891cea28a2641978",
        "fex": "efe2bb7c63733a9b8682913441e592119a0d3863"
      },
      "dependencies": [
        "Valve Steam Runtime 4 ARM64 · 4.0.20261209.273066 (appid 4185400)",
        "UMU 1.4.4 + correção offline ainda não admitida",
        "Prefixo privado e validação PE/ABI por título"
      ],
      "artifacts": [
        {
          "name": "proton-cachyos-11.0-20261204-slr-arm64.tar.xz",
          "origin": "https://github.com/CachyOS/proton-cachyos/releases/download/cachyos-11.0-20261204-slr/proton-cachyos-11.0-20261204-slr-arm64.tar.xz",
          "architecture": "ARM64",
          "bytes": 373074092,
          "expandedBytes": 2292804275,
          "sha256": "71d33d0144bf6baf30fc8f99fcced94d65f475b5d80be5e88ded54d8ba579d8d",
          "hashOrigin": "publisher",
          "state": "bytes-verified",
          "custody": "historical-remote",
          "independentSignature": "pending"
        },
        {
          "name": "SteamLinuxRuntime_4-arm64.tar.xz",
          "origin": "https://repo.steampowered.com/steamrt4/images/4.0.20261209.273066/SteamLinuxRuntime_4-arm64.tar.xz",
          "architecture": "ARM64",
          "bytes": 99008640,
          "expandedBytes": 466598052,
          "sha256": "2382203671c227d563dbae48d3bc5efc7bdc9c2ccc3a062ca9ee90a335d0de64",
          "hashOrigin": "publisher",
          "state": "bytes-verified",
          "custody": "historical-remote",
          "independentSignature": "pending"
        }
      ],
      "minStagingBytes": 6442450944,
      "note": "Os dois arquivos tinham tamanho/SHA do publicador conferidos e inventário remoto ARM64. Assinatura independente, instalação e execução ainda pendentes. Cobertura Windows experimental."
    },
    {
      "id": "wine-11.0-source-reference",
      "family": "wine",
      "version": "Wine 11.0 · referência de fonte independente",
      "routes": [
        "win32",
        "win64"
      ],
      "state": "catalog-only",
      "origin": "https://www.winehq.org/news/2026011301",
      "sourceCommit": null,
      "sourceTree": null,
      "sourceBytesObserved": null,
      "embedded": null,
      "artifacts": [],
      "minStagingBytes": null,
      "dependencies": [
        "Pacote Wine com versão e ABI compatíveis com o ARM64",
        "Tradutor de PE da arquitetura correspondente, comprovado separadamente"
      ],
      "note": "Referência oficial; não há binário coerente e verificado neste catálogo. Não se pode trocar o Wine interno do Proton isoladamente."
    }
  ],
  "inputSha256": {
    "advanced-runtime-artifact-custody-REVIEW-ONLY/ARTIFACT-PINS.json": "b067dcb2f1ec3a84bd2c79242c64f4d86a78252dc55716e5f3c9e4b44046f7ef",
    "arquitetura-pd-rosemary-FEX2612-source-REVIEW-ONLY/SOURCE-LOCK.json": "86f8d550881d68b5f73dcfe38097e8c32113cf6a867c1cb126882ba91d62d21d",
    "arquitetura-pd-rosemary-FEX2612-source-REVIEW-ONLY/HANDOFF.md": "d0869580dc2b22327ee486b0c4dbc45251d203cc3f76c7558d13e6d90e2621b5",
    "arquitetura-pd-rosemary-FEX-rootfs-intake-REVIEW-ONLY/CUSTODIA.md": "db238fe218b72dc8c1979c2e74263ee3d6486a84f6c44ec14c95385f88837eb2",
    "advanced-proton-arm64-offline-REVIEW-ONLY/HANDOFF.md": "7665d946beef1b8848cac02b4d6552d4e631f3f64a19808d7971fe0b12677fe1",
    "advanced-gaming-runtime-dependency-handoff-REVIEW-ONLY/HANDOFF.md": "e6634365c60d106d3874f4a2634b288c1bf1cff5d29bf558af8f746b51777ddb",
    "advanced-proton-offline-readiness-REVIEW-ONLY/GATES.json": "5c398aca76726e023882d6957c42f496a75225834389d2e5286ca0a3672497b5",
    "advanced-altare-proton-custody-REVIEW-ONLY/final-custody.log": "16f81986b5139adb8e3fe6890dd85f275e18e9f95c0c5b32409a3b0b7871080d",
    "advanced-fex-api-thunk-smoke-REVIEW-ONLY/HANDOFF.md": "bf942b0cac124944d33fe80f250d219955d886fed72d3d61bdc357d7bc05f03c",
    "advanced-altare-proton-inventory-REVIEW-ONLY/proton-arm64.json": "109b8dad34518a44bf42528e7f377378a5b314a22750786b8c10253c27614d21",
    "advanced-altare-proton-inventory-REVIEW-ONLY/steamrt4-arm64.json": "a404d1749c05466d534c203e6ce14d533c4d42e747ce7611b6ed2d2621e67489"
  }
}
