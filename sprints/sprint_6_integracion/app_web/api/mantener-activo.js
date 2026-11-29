// Tarea programada de Vercel (vercel.json → "crons"): tres veces al día (7:00, 13:00 y 21:00 de Colombia) hace unas
// lecturas mínimas a Supabase. En el plan gratuito, Supabase pausa el proyecto si en 7 días recibe muy pocas consultas
// («unas cuantas al día» es lo que pide su documentación), y con el proyecto pausado la app no puede iniciar sesión ni
// guardar aspirantes. Cada corrida lee 1 fila de cuatro tablas de solo lectura con la clave PUBLICABLE, la misma que ya
// va en el navegador. No escribe nada ni usa la clave secreta. Si el proyecto de Vercel tiene CRON_SECRET, Vercel la
// envía en la cabecera Authorization y aquí se exige; sin ella, la ruta solo hace esas lecturas públicas.
const TABLAS = [
  "prediccion?select=inscripcion_id&limit=1",
  "dataset_matricula?select=inscripcion_id&limit=1",
  "dataset_caracteristicas?select=inscripcion_id&limit=1",
  "explicacion_prediccion?select=inscripcion_id&limit=1",
];

module.exports = async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const secreto = process.env.CRON_SECRET;
  if (secreto && req.headers.authorization !== `Bearer ${secreto}`) {
    res.status(401).json({ ok: false, error: "No autorizado" });
    return;
  }
  const primero = (...nombres) => nombres.map((n) => (process.env[n] || "").trim()).find(Boolean) || "";
  const url = primero("SUPABASE_URL", "NEXT_PUBLIC_SUPABASE_URL").replace(/\/$/, "");
  const clave = primero("SUPABASE_KEY", "SUPABASE_PUBLISHABLE_KEY", "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY",
    "SUPABASE_ANON_KEY", "NEXT_PUBLIC_SUPABASE_ANON_KEY");
  if (!/^https:\/\/[a-z0-9]+\.supabase\.co$/.test(url) || !clave) {
    res.status(500).json({ ok: false, error: "Faltan SUPABASE_URL y SUPABASE_KEY en las variables de entorno de Vercel" });
    return;
  }
  if (clave.startsWith("sb_secret_")) {
    res.status(500).json({ ok: false, error: "SUPABASE_KEY debe ser la clave publicable, nunca la secreta" });
    return;
  }
  const inicio = Date.now(), consultas = [];
  for (const tabla of TABLAS) {                       // una tras otra: son pocas y así no se disparan juntas
    try {
      const r = await fetch(`${url}/rest/v1/${tabla}`, { headers: { apikey: clave, Accept: "application/json" } });
      consultas.push({ tabla: tabla.split("?")[0], supabase: r.status, filas: r.ok ? (await r.json()).length : 0 });
    } catch (e) {
      consultas.push({ tabla: tabla.split("?")[0], error: `Supabase no respondió: ${e.message}` });
    }
  }
  const ok = consultas.every((c) => c.supabase === 200);
  res.status(ok ? 200 : 502).json({ ok, consultas, ms: Date.now() - inicio, fecha: new Date().toISOString() });
};
