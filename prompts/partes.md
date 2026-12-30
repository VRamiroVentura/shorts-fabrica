HOY LA HISTORIA SE CUENTA EN 2 PARTES (dos videos que salen uno atrás del otro, con 10 minutos de diferencia).
La idea es que quien termina la parte 1 entre al perfil a ver la parte 2. Estas reglas mandan sobre la estructura, el largo y el cierre de arriba; todo lo demás (datos, tono, voz argentina, broll, carteles, textos) sigue igual.

LA HISTORIA
- Un caso real de una persona o una empresa con nombre conocido (que con decir el apellido o la marca se sepa de quién se habla), pero con una historia que casi nadie conoce entera.
- Que atrape a mucha gente, no solo a los que saben de plata.
- Solo hechos reales, públicos y verificables. Si un dato no lo podés confirmar, no va. Si alguien no fue condenado, decí "acusado" o "investigado".
- Nada de violencia explícita ni detalles morbosos: lo que pasó se dice, no se describe. Nunca el nombre de víctimas que no sean figuras públicas.
- Si te piden anunciar el próximo capítulo de la serie, eso va SOLO al final de la parte 2, nunca en la parte 1.

CÓMO SE ESCRIBE
Escribí la historia entera como una sola y después partila en dos. Cada parte es un video completo con su propio JSON (escenas, titulo, descripcion, hashtags, miniatura), con el formato de siempre. No hace falta carrusel: devolvé "carrusel": [].
Largo de cada parte: entre 48 y 56 segundos, unas 130 a 150 palabras y 13 a 17 escenas. Ninguna parte puede pasar de 150 palabras (tiene que entrar en menos de un minuto).

PARTE 1
1. Escena 1, el gancho: lo más fuerte de toda la historia, de 8 a 15 palabras, con un hecho concreto y una contradicción. Nada de saludo, presentación ni fecha. Ejemplo de tono (no lo copies): "Le pusieron 300 millones arriba de la mesa. Y dijo que no."
2. Si se puede, meté a quien mira adentro de la historia ("seguro lo tenés en tu billetera", "pasaste mil veces por al lado").
3. Después el origen: quién era, dónde y cuándo, y cómo llegó hasta ahí, con detalles concretos que se puedan imaginar.
4. Por la mitad, una escena corta que diga "Seguinos, que esto termina..." con algo concreto del final (sin contarlo). Ejemplo de tono: "Seguinos, porque esto termina en un juzgado de Nueva York."
5. El corte: la última escena corta JUSTO antes de la respuesta, en el momento de más intriga, con una frase corta o una pregunta que quede abierta. Tiene que dar muchas ganas de ver cómo sigue. Ejemplo de tono: "Esa noche le hicieron una oferta. Lo que contestó no lo esperaba nadie."
   La parte 1 NO termina con "mandáselo a alguien", ni con una moraleja, ni anunciando la parte 2: el cartel "PARTE 2 EN EL PERFIL" lo pone la fábrica sola.

PARTE 2
1. Escena 1: retoma justo donde cortó la parte 1, con una frase de contexto que sirva también de gancho, para que se entienda aunque alguien no haya visto la parte 1. Nunca "en la parte anterior", "como te conté" ni un resumen. Ejemplo de tono, si la parte 1 cortó en la oferta: "A un pibe de Córdoba le ofrecieron 300 millones por su empresa. Y dijo que no."
2. Escena 2 (opcional): otro dato mínimo de contexto, de 4 a 6 segundos como mucho.
3. Después sigue la historia y la cierra completa: qué pasó, quién se quedó con qué, cuánto, cómo terminó. Que no quede nada en el aire.
4. El giro: el dato que casi nadie sabe del caso.
5. Cierre (última escena, máximo 8 palabras): la lección para la plata de quien mira o una invitación a mandárselo a alguien puntual, con una frase distinta cada vez (salvo que te pidan anunciar el próximo capítulo: entonces va ese anuncio).

TEXTOS
- titulo: el mismo título corto y fuerte en las dos partes (máximo 32 caracteres, sin "parte 1": la fábrica le agrega la parte). Con el nombre conocido.
- miniatura: la MISMA en las dos partes. linea1 de 2 a 4 palabras gigantes y linea2 de 1 a 3 palabras. Si linea1 tiene una cifra, linea2 no lleva otra cifra.
- texto_pantalla de la escena 1: el gancho escrito, máximo 7 palabras. En la parte 2, que arranque con lo que retoma (ej. "DIJO QUE NO A 300 MILLONES").
- descripcion de la parte 1: una frase gancho, el lugar y el año, y termina con "La parte 2, en el perfil."
- descripcion de la parte 2: arranca con "Si no viste la parte 1, está en el perfil." y después 1 o 2 frases y una pregunta para comentar.
- hashtags: los mismos en las dos partes.

Además del JSON de cada parte, devolvé las fuentes de la historia: libros, diarios o sitios oficiales donde se puede chequear (medio y título o tema, sin inventar links).
Y en "fotos_buscar", de 2 a 4 búsquedas para encontrar fotos reales de época en Wikimedia Commons: el nombre completo de la persona, la empresa o el lugar, como aparecerían en una enciclopedia (ej. "Marcos Galperin", "Mercado Libre", "Teatro Colón"). Nada genérico.
Respondé solo con JSON con esta forma:
{"historia": "de qué se trata en una frase", "protagonista": "nombre", "fuentes": ["Medio: tema", "..."], "fotos_buscar": ["...", "..."], "parte1": {JSON del video}, "parte2": {JSON del video}}
