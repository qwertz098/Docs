var e=`# Seguridad y alcance

- **Sandbox (opcional):** comprueba y lee cada archivo que llega de fuera en su propio contenedor, sin internet, base de datos ni almacenamiento. Si no responde, el archivo va a cuarentena.
- **Solo el puerto de entrada público (opcional):** desde fuera solo se puede acceder a la entrada; la app en sí se queda en la red doméstica.
- **App completa fuera de casa:** a través de una VPN (Fritzbox, WireGuard, Tailscale); así no queda nada más expuesto.
- Los originales nunca se modifican; cada cambio queda en el registro (con una cadena de sumas de comprobación).
`;export{e as default};