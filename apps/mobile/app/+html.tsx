import { ScrollViewStyleReset } from "expo-router/html";
import type { PropsWithChildren } from "react";

/**
 * HTML shell para web (Expo Router).
 * Define favicon, meta tags e estilos base.
 */
export default function Root({ children }: PropsWithChildren) {
  return (
    <html lang="pt-BR">
      <head>
        <meta charSet="utf-8" />
        <meta httpEquiv="X-UA-Compatible" content="IE=edge" />
        <meta
          name="viewport"
          content="width=device-width, initial-scale=1, shrink-to-fit=no"
        />
        {/* Favicon — aparece na aba do navegador */}
        <link rel="icon" type="image/png" href="/favicon.png" />
        <link rel="apple-touch-icon" href="/favicon.png" />

        {/* Título e descrição */}
        <title>ProtegEla</title>
        <meta
          name="description"
          content="ProtegEla — Segurança feminina em São Paulo"
        />

        <ScrollViewStyleReset />

        <style dangerouslySetInnerHTML={{ __html: rootStyle }} />
      </head>
      <body>{children}</body>
    </html>
  );
}

const rootStyle = `
  html, body {
    width: 100%;
    height: 100%;
    margin: 0;
    padding: 0;
    background-color: #0d0620;
    display: flex;
    justify-content: center;
    align-items: center;
  }

  #root {
    width: 100%;
    height: 100%;
    max-width: 430px;
    max-height: 100vh;
    background-color: #160b2e;
    border-radius: 36px;
    overflow: hidden;
    box-shadow: 0 32px 80px rgba(106, 27, 154, 0.5), 0 0 0 1px rgba(180, 100, 255, 0.15);
    position: relative;
  }

  /* Em telas menores (celular real), sem borda */
  @media (max-width: 500px) {
    html, body {
      background-color: #160b2e;
    }
    #root {
      border-radius: 0;
      box-shadow: none;
      max-height: 100%;
    }
  }
`;
