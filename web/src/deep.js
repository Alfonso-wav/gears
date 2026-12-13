// Fourth level: the microscopic inside of a level-3 part (PC › CPU › chiplet › transistor).
// Models: blender/deep_builders.py → public/models/sub_<a>_<b>_<c>.glb. Not to scale: the text says how much.

import { tale } from "./subcomponents2.js";

const micro = { kicker: "al microscopio" };

export const DEEP = {
  "cpu/dies/core": tale({
    ...micro, same: true, parent: "cpu/dies", parentName: "Chiplet", name: "Núcleo", parts: ["cores"], anchor: "^core\\d\\d$",
    view: [0.5, 0.9, 0.75],
    intro: ["Un núcleo", "Uno de los ocho núcleos del chiplet: unos 2,5 × 2,7 mm. Cada bloque hace un trabajo distinto del recorrido de una instrucción.", "~500 millones de transistores · ×10"],
    order: ["frontend", "rename", "alus", "fpu", "loadstore", "l1", "l2"],
    steps: [
      ["Búsqueda", "Búsqueda y decodificación", "Trae instrucciones de la memoria, adivina hacia dónde saltará el programa (predictor de saltos) y las traduce a microoperaciones sencillas."],
      ["Planificador", "Renombrado y planificación", "Reordena las microoperaciones: en lugar de esperar a la anterior, lanza cualquiera cuyos datos ya estén listos. Así el núcleo no se queda parado."],
      ["ALU", "Unidades de enteros", "Cuatro ALU que suman, restan, comparan y desplazan bits. Hacen la mayor parte del trabajo de cualquier programa."],
      ["FPU", "Unidad vectorial", "Cuentas con decimales y con vectores: la misma operación sobre 8 o 16 números a la vez. Vídeo, juegos, IA."],
      ["Carga", "Carga y almacenamiento", "Lleva datos entre los registros y la memoria. Calcula direcciones y comprueba que el orden de lecturas y escrituras sea correcto."],
      ["L1", "Cachés L1", "32 KB de instrucciones y 48 KB de datos, a 4 ciclos de distancia. Casi todo lo que el núcleo necesita ya está aquí."],
      ["L2", "Caché L2", "1 MB privado del núcleo. Si algo no está en la L1 se busca aquí; si tampoco, en la L3 compartida."],
    ],
    end: ["Despiece", "Todo el núcleo", "Buscar → decodificar → planificar → ejecutar → guardar, varias instrucciones por ciclo, 5.000 millones de ciclos por segundo."],
  }),

  "cpu/dies/transistor": tale({
    ...micro, parent: "cpu/dies", parentName: "Chiplet", name: "Transistor", parts: ["silicon"], match: ["substrate"],
    view: [0.75, 0.6, 0.9],
    intro: ["Un transistor", "La pieza mínima de todo lo anterior: un interruptor controlado por tensión, de unas decenas de nanómetros. El chiplet tiene 8.000 millones.", "Nanoláminas (GAA) · ampliado ×1.000.000"],
    order: ["metal", "contacts", "gate", "spacers", "oxide"],
    steps: [
      ["Metal", "El primer nivel de metal", "Las pistas de cobre más finas, que conectan este transistor con sus vecinos. Encima vienen otras quince capas."],
      ["Contactos", "Los contactos", "Pilares de metal que bajan hasta la fuente, el drenador y la puerta."],
      ["Puerta", "La puerta", "El «botón» del interruptor. Envuelve las láminas de silicio por los cuatro lados: con tensión, deja pasar corriente; sin ella, la corta. Por eso se llama gate-all-around."],
      ["Espaciadores", "Los espaciadores", "Aislante a los lados de la puerta para que no toque la fuente ni el drenador."],
      ["Óxido", "El óxido de puerta", "Una capa aislante de unos pocos átomos de grosor entre la puerta y el canal. La tensión de la puerta actúa a través de ella sin que pase corriente."],
      ["Canal", "Las nanoláminas", "Tres láminas de silicio apiladas: el canal por donde pasan los electrones. Tres láminas conducen más que una, sin ocupar más superficie.", { same: true, focus: ["sheets"] }],
      ["Fuente y drenador", "Fuente y drenador", "Silicio con impurezas añadidas: por un lado entran los electrones y por el otro salen. Un 1 o un 0 es, al final, si pasan o no.", { same: true, focus: ["source_drain"] }],
    ],
    end: ["Despiece", "Todo el transistor", "Puerta + canal + fuente + drenador. Combinando miles de millones se construye todo lo demás: sumadores, cachés, núcleos."],
  }),

  "gpu/chip/sm": tale({
    ...micro, parent: "gpu/chip", parentName: "Chip gráfico", name: "Multiprocesador", parts: ["blocks"], anchor: "^sms$",
    view: [0.5, 0.9, 0.75],
    intro: ["Un multiprocesador (SM)", "Uno de los 48 bloques azules del chip. Es la unidad que de verdad ejecuta los programas de sombreado.", "128 núcleos · 4 particiones · ×20"],
    order: ["l1", "rt", "schedulers", "registers", "cores", "tensor"],
    steps: [
      ["L1", "Caché L1 y memoria compartida", "128 KB que los 128 núcleos comparten: así varios hilos pueden colaborar en el mismo trozo de imagen."],
      ["RT", "Núcleo RT y texturas", "Hardware especializado: uno calcula dónde rebotan los rayos de luz (trazado de rayos) y el otro lee y filtra texturas."],
      ["Planificadores", "Planificadores de warps", "Agrupan los hilos de 32 en 32 (un «warp») y cada ciclo eligen cuál está listo para ejecutar. Mientras uno espera datos, otro trabaja."],
      ["Registros", "El banco de registros", "La memoria más rápida del chip: 256 KB por SM, para que miles de hilos tengan sus variables a mano a la vez."],
      ["Núcleos", "Los núcleos FP32", "32 por partición. Cada uno solo sabe multiplicar y sumar decimales, pero los 32 hacen la misma operación a la vez sobre 32 píxeles distintos."],
      ["Tensor", "Los núcleos tensor", "Multiplican matrices enteras de un golpe: la base de la IA y del reescalado de imagen."],
    ],
    end: ["Despiece", "Todo el SM", "Cuatro particiones gemelas alrededor de una caché compartida. La gráfica tiene 48 copias de esto trabajando en paralelo."],
  }),

  "ram/chip/cell": tale({
    ...micro, parent: "ram/chip", parentName: "Chip DRAM", name: "Celdas", parts: ["banks"], match: ["substrate"],
    view: [0.6, 0.75, 0.9],
    intro: ["Las celdas de memoria", "Un rincón de un banco. Cada bit es un condensador alto y estrecho con un transistor debajo que hace de puerta.", "1 transistor + 1 condensador por bit · ×100.000"],
    order: ["plate", "capacitors", "bitlines", "wordlines"],
    steps: [
      ["Placa", "La placa común", "La otra cara de todos los condensadores a la vez, conectada a una tensión fija."],
      ["Condensadores", "Los condensadores", "Columnas altísimas para guardar más carga ocupando poca superficie. Cargado = 1, descargado = 0. Pierden la carga en milisegundos: por eso la memoria se refresca sin parar."],
      ["Bits", "Las líneas de bit", "Por aquí sale la carga del condensador cuando se lee. Es tan poca que un amplificador al final de la línea tiene que adivinar si era un 1 o un 0."],
      ["Palabra", "Las líneas de palabra", "Enterradas en el silicio. Al activar una, se abren a la vez los transistores de toda una fila: leer un bit significa leer la fila entera."],
      ["Transistores", "Los transistores de acceso", "Las barras diagonales: el interruptor de cada celda, entre su condensador y su línea de bit.", { same: true, focus: ["active"] }],
    ],
    end: ["Despiece", "Toda la celda", "Fila (palabra) × columna (bit) = una celda. 17.000 millones por chip."],
  }),

  "ssd/nand/string": tale({
    ...micro, parent: "ssd/nand", parentName: "Chip NAND", name: "Cadena 3D", parts: ["array"],
    view: [0.45, 0.55, 1],
    intro: ["Una cadena de celdas 3D", "Un agujero vertical atraviesa todos los pisos. Cada cruce entre el agujero y un piso es una celda que guarda bits.", "Trampa de carga · ×100.000"],
    order: ["blocking", "trap", "tunnel", "channel", "core"],
    steps: [
      ["Bloqueo", "El óxido de bloqueo", "La capa exterior del agujero: aísla la celda de la puerta (el piso) que la rodea."],
      ["Trampa", "La capa de atrapamiento", "El corazón de la memoria: nitruro de silicio que atrapa electrones (en azul) y no los suelta durante años. Cuantos más electrones, más alto el «nivel» de la celda: 8 niveles = 3 bits."],
      ["Túnel", "El óxido de túnel", "Tan fino que, con 20 V en la puerta, los electrones lo atraviesan por efecto túnel. Con tensión normal, no pasa nada: el dato se queda."],
      ["Canal", "El canal", "Un tubo de silicio que recorre toda la cadena. Para leer, se mide si la corriente pasa por él con una tensión concreta en cada piso."],
      ["Núcleo", "El núcleo", "Relleno aislante en el centro del tubo."],
      ["Pisos", "Los pisos", "Capas alternas de metal (las puertas de cada celda) y aislante. Más pisos = más bits en el mismo espacio. Lo cortamos por la mitad para ver dentro.", { same: true, focus: ["wordlines"] }],
    ],
    end: ["Despiece", "Toda la cadena", "Cinco tubos concéntricos que atraviesan más de 200 pisos: una torre de celdas en un agujero de 100 nanómetros."],
  }),

  "cpu/substrate/via": tale({
    ...micro, parent: "cpu/substrate", parentName: "Sustrato", name: "Vía", parts: ["core"],
    view: [0.45, 0.45, 1],
    intro: ["Una vía, cortada", "El camino vertical por el que una señal atraviesa el sustrato de un lado al otro.", "Ampliado ×100"],
    order: ["bump", "microvias", "buildup_top", "buildup_bottom", "barrel"],
    steps: [
      ["Bump", "El bump", "Arriba, la bolita de soldadura que conecta con el chiplet."],
      ["Microvías", "Las microvías", "Taladros cónicos de unas decenas de micras hechos con láser y rellenos de cobre, apilados unos sobre otros para bajar capa a capa."],
      ["Capas sup.", "Las capas superiores", "Aislante con pistas de cobre: aquí la señal puede desviarse hacia los lados antes de seguir bajando."],
      ["Capas inf.", "Las capas inferiores", "Lo mismo por debajo, hasta el contacto LGA."],
      ["Vía pasante", "La vía pasante", "Un taladro mecánico que atraviesa el núcleo, con las paredes recubiertas de cobre y relleno de resina."],
      ["Núcleo", "El núcleo", "Haces de fibra de vidrio tejidos (los cilindros claros) en resina epoxi. Le dan rigidez a todo el sustrato.", { same: true, focus: ["core"] }],
    ],
    end: ["Despiece", "Toda la vía", "Bump → microvías → vía pasante → microvías → contacto: miles de caminos así unen el chip con el zócalo."],
  }),

  "cooler/heatpipe/wick": tale({
    ...micro, parent: "cooler/heatpipe", parentName: "Heatpipe", name: "Mecha", parts: ["wick_front", "wick_back"],
    view: [0.55, 0.7, 0.9],
    intro: ["La mecha al microscopio", "Granos de cobre de una décima de milímetro, horneados hasta que se sueldan entre sí sin llegar a fundirse.", "Cobre sinterizado · ampliado ×200"],
    order: ["water", "particles"],
    steps: [
      ["Agua", "El agua en los poros", "El agua líquida se mete en los huecos entre granos. La tensión superficial la arrastra de poro en poro hacia donde la mecha está seca: la zona caliente."],
      ["Granos", "Los granos de cobre", "Cuanto más pequeños los poros, más fuerte tira la capilaridad (y puede subir el agua contra la gravedad), pero más le cuesta al agua avanzar. Es un compromiso."],
      ["Pared", "La pared", "Los granos están soldados a la pared del tubo: el calor pasa del cobre al agua de los poros, y el agua hierve.", { same: true, focus: ["wall"] }],
    ],
    end: ["Despiece", "Toda la mecha", "Una esponja de metal: conduce el calor como el cobre y bombea agua como un papel secante."],
  }),

  "psu/transformer/litz": tale({
    ...micro, parent: "psu/transformer", parentName: "Transformador", name: "Hilo de Litz", parts: ["primary"],
    view: [0.8, 0.45, 0.9],
    intro: ["El hilo de Litz", "Lo que parece un solo hilo son decenas de hilos finísimos, aislados uno a uno y trenzados.", "49 hilos · ampliado ×20"],
    order: ["serving", "enamel"],
    steps: [
      ["Recubrimiento", "El recubrimiento textil", "Una funda de hilo que mantiene el haz unido y lo protege al bobinarlo."],
      ["Esmalte", "El esmalte", "Cada hilo lleva su propio barniz aislante. Si se tocaran, el conjunto se comportaría como un solo hilo grueso."],
      ["Hilos", "Los 49 hilos", "A 100 kHz la corriente solo circula por la piel del conductor (efecto pelicular): el centro de un hilo grueso no se usa. Muchos hilos finos suman mucha más «piel» y se calientan menos.", { same: true, focus: ["strands"] }],
    ],
    end: ["Despiece", "Todo el hilo", "La alta frecuencia hace pequeño el transformador; el hilo de Litz evita que se caliente."],
  }),
};
