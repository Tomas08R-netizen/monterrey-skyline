# Monterrey Skyline

App interna para buscar proyectos, comparar de 2 a 4 y descargar la comparativa en PDF. También muestra cómo cambian los precios. Lee la base de Supabase de Monterrey Skyline.

## Publicar en Streamlit Community Cloud

1. En https://share.streamlit.io elige **Create app**, este repositorio y el archivo `app.py`.
2. En **Advanced settings → Secrets** pega:

   ```toml
   SUPABASE_URL = "https://pfagvjhthseasgukpgcg.supabase.co"
   SUPABASE_KEY = "la llave publishable del proyecto"
   ```

   La llave está en Supabase, en **Project Settings → API Keys**. Usa la *publishable*, nunca la *secret*.
3. Presiona **Deploy**.

## Dar acceso a una persona

1. En Supabase: **Authentication → Users → Add user**, con su correo y contraseña, y marca **Auto Confirm User**.
2. En el editor SQL: `insert into usuarios_app (email, nombre) values ('correo@ejemplo.com', 'Nombre');` El correo va en minúsculas.

Para quitar el acceso: `delete from usuarios_app where email = 'correo@ejemplo.com';`

Una cuenta que no esté en `usuarios_app` no puede ver ningún dato.

## Archivos

- `app.py`: pantallas
- `datos.py`: conexión con Supabase y fotos
- `pdf.py`: diseño del PDF
- `assets/`: logo, portada y fotos. `assets/hero.jpg` es de Gino Gonzalez, publicada en Pexels.

## Probar en tu computadora

`pip install -r requirements.txt`, crea `.streamlit/secrets.toml` con los dos valores de arriba y ejecuta `streamlit run app.py`. El PDF necesita Pango instalado.
