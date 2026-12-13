// Third level: the inside of one part of a component (PC › CPU › substrate).
// Same format as components.js, plus:
//   parent: component key the story opens from
//   parts:  ids of the parent's parts that open it (click, or the "Ver por dentro" button)
//   anchor: optional regex on mesh names inside that part; the morph aligns the clicked mesh
//           (e.g. one RAM chip out of eight) instead of the whole part
// Models: blender/build_subcomponents.py → public/models/sub_<parent>_<id>.glb (key "<parent>/<id>")

import { COMPONENTS } from "./components.js";

const card = (kicker, title, body, spec = "") => `
  <div class="card">
    <div class="kicker">${kicker}</div>
    <h2>${title}</h2>
    <p>${body}</p>
    ${spec ? `<div class="spec">${spec}</div>` : ""}
  </div>`;

const intro = (parent, name, body, spec) => `
  <div class="card">
    <button class="back-inline" data-back>← Volver a ${COMPONENTS[parent].name.toLowerCase()}</button>
    <div class="kicker">${COMPONENTS[parent].name} · por dentro</div>
    <h2>${name}</h2>
    <p>${body}</p>
    ${spec ? `<div class="spec">${spec}</div>` : ""}
  </div>`;

const upTo = (ids, n) => Object.fromEntries(ids.slice(0, n).map((id) => [id, 1]));

const SUB_ORDER = ["caps", "top", "signals", "plane", "core", "buildup_bottom", "lga"];
const DIE_ORDER = ["bumps", "metal_top", "metal_mid", "metal_low", "l3", "cores"];
const RAM_ORDER = ["mold", "wires", "banks", "die", "balls"];
const NAND_ORDER = ["mold", "wires", "array", "dies", "balls"];
const TR_ORDER = ["core_top", "tape", "secondary", "insulation", "primary", "bobbin", "core_bottom"];
const HP_ORDER = ["shell_front", "wick_front", "vapor"];

export const SUBCOMPONENTS = {
  "cpu/substrate": {
    name: "Sustrato",
    parent: "cpu",
    parts: ["substrate"],
    view: [0.6, 0.75, 0.85],
    steps: [
      { title: "Sustrato", html: intro("cpu", "El sustrato por dentro",
          "Parece una placa verde de 1 mm, pero es un rascacielos de capas de cobre y aislante. Su trabajo: unir los chiplets, que hablan en micras, con el zócalo, que habla en milímetros.",
          "37,5 × 37,5 mm · ~1,2 mm · 12+ capas"), explode: {} },
      { title: "Condensadores", html: card("01", "Condensadores de desacoplo",
          "Pequeños depósitos de carga pegados a los chips. Cuando un núcleo pasa de reposo a plena carga en nanosegundos, la corriente sale de aquí antes de que la placa base pueda reaccionar."),
        explode: upTo(SUB_ORDER, 1), focus: ["caps"] },
      { title: "Bumps C4", html: card("02", "Máscara y bumps C4",
          "Miles de bolitas de soldadura, una cada 0,15 mm en la realidad, sobre las que se sueldan los chiplets boca abajo. El contorno dorado marca dónde va cada chip.",
          "Aquí espaciados ×4 para que se vean"),
        explode: upTo(SUB_ORDER, 2), focus: ["top"], zoom: 0.8 },
      { title: "Señales", html: card("03", "Capas de señales",
          "Pistas de cobre de unas micras que se abren en abanico (fan-out) desde debajo de cada chip hacia los bordes. Las doradas son el enlace entre chiplets: los núcleos y el chip de E/S se hablan por aquí."),
        explode: upTo(SUB_ORDER, 3), focus: ["signals"] },
      { title: "Planos", html: card("04", "Planos de alimentación",
          "Láminas enteras de cobre, repartidas por zonas: cada una lleva un voltaje distinto (núcleos, caché, E/S) o la tierra. Cuanto más cobre, menos resistencia y menos caída de tensión."),
        explode: upTo(SUB_ORDER, 4), focus: ["plane"] },
      { title: "Núcleo", html: card("05", "El núcleo",
          "Fibra de vidrio con resina: le da rigidez para que no se doble con el calor. Cientos de vías pasantes, tubitos de cobre taladrados, conectan las capas de arriba con las de abajo."),
        explode: upTo(SUB_ORDER, 5), focus: ["core"] },
      { title: "Capas inferiores", html: card("06", "Capas inferiores",
          "El mismo truco que arriba pero al revés: las pistas reagrupan las señales hacia la rejilla de contactos de la base."),
        explode: upTo(SUB_ORDER, 6), focus: ["buildup_bottom"], view: [0.6, -0.5, 0.9] },
      { title: "LGA", html: card("07", "Contactos LGA",
          "La última capa: más de mil almohadillas doradas que tocan los pines del zócalo. Desde aquí la energía y los datos suben, capa a capa, hasta los chips."),
        explode: upTo(SUB_ORDER, 7), focus: ["lga"], view: [0.5, -0.75, 0.9] },
      { title: "Despiece", html: card("08", "Todas las capas",
          "Chips → bumps → señales → planos → núcleo → capas inferiores → zócalo. En la realidad todo esto cabe en poco más de un milímetro."),
        explode: { "*": 1 }, view: [0.9, 0.45, 1] },
    ],
  },

  "cpu/dies": {
    name: "Chiplet",
    parent: "cpu",
    parts: ["dies"],
    anchor: "^ccd\\d$",
    view: [0.55, 0.8, 0.85],
    steps: [
      { title: "Chiplet", html: intro("cpu", "Un chiplet de núcleos",
          "10 × 7 mm de silicio con unos 8.000 millones de transistores. Lo vemos boca arriba; en la CPU real va boca abajo («flip-chip»), con los bumps mirando al sustrato.",
          "8 núcleos · 32 MB de L3 · 5 nm"), explode: {} },
      { title: "Microbumps", html: card("01", "Las conexiones",
          "Columnitas de cobre y soldadura por las que entran la energía y salen los datos. Unas pocas miles para todo el chip."),
        explode: upTo(DIE_ORDER, 1), focus: ["bumps"] },
      { title: "Metal superior", html: card("02", "Metal superior: la energía",
          "Las capas de cobre más gruesas, en rejilla. Reparten la corriente (más de 100 A en total) a todos los rincones del chip con la menor pérdida posible."),
        explode: upTo(DIE_ORDER, 2), focus: ["metal_top"] },
      { title: "Metal medio", html: card("03", "Metal medio: las autopistas",
          "Pistas largas que cruzan el chip llevando datos entre núcleos y caché. Cada capa va perpendicular a la anterior y se conectan con vías verticales."),
        explode: upTo(DIE_ORDER, 3), focus: ["metal_mid"] },
      { title: "Metal fino", html: card("04", "Metal fino: el cableado local",
          "Hilos de cobre de pocas decenas de nanómetros que unen transistores vecinos. En total, un chip lleva kilómetros de cable apilados en más de 15 capas.",
          "Dibujadas ×1000 más gruesas"),
        explode: upTo(DIE_ORDER, 4), focus: ["metal_low"] },
      { title: "Caché L3", html: card("05", "La caché L3",
          "La franja central es memoria SRAM: cada bit son 6 transistores que mantienen su valor mientras haya corriente. Los 8 núcleos la comparten: si uno ya leyó un dato, los demás lo encuentran aquí sin ir a la RAM."),
        explode: upTo(DIE_ORDER, 5), focus: ["l3"], zoom: 0.85 },
      { title: "Núcleos", html: card("06", "Los núcleos",
          "Cada bloque azul es un núcleo completo: una parte busca y decodifica instrucciones, otra hace cuentas con enteros, otra con decimales (FPU), y la franja morada es su caché L2 privada."),
        explode: upTo(DIE_ORDER, 6), focus: ["cores"], zoom: 0.85 },
      { title: "Silicio", html: card("07", "La base de silicio",
          "Todo lo anterior se fabrica encima de una oblea de silicio puro, capa a capa, con luz ultravioleta extrema. Los transistores están en la superficie: el resto del grosor es soporte."),
        explode: { "*": 1 }, focus: ["silicon"], view: [0.7, 0.35, 1] },
    ],
  },

  "ram/chip": {
    name: "Chip DRAM",
    parent: "ram",
    parts: ["chips_front", "chips_back"],
    anchor: "^chip_[ab]\\d$",
    view: [0.55, 0.85, 0.8],
    steps: [
      { title: "Chip DRAM", html: intro("ram", "Un chip de memoria",
          "Cada uno de los 16 chips del módulo guarda 16 gigabits: más de 17.000 millones de condensadores diminutos.",
          "16 Gb · FBGA de 78 bolas"), explode: {} },
      { title: "Encapsulado", html: card("01", "El encapsulado",
          "Resina epoxi negra que protege el silicio de la luz, la humedad y los golpes. Lo que lees encima es solo la referencia del fabricante."),
        explode: upTo(RAM_ORDER, 1), focus: ["mold"] },
      { title: "Hilos", html: card("02", "Hilos de oro",
          "Más finos que un pelo (25 µm). Unen las almohadillas del chip con el sustrato, soldados uno a uno por una máquina a miles por minuto."),
        explode: upTo(RAM_ORDER, 2), focus: ["wires"], zoom: 0.85 },
      { title: "Bancos", html: card("03", "Los 32 bancos",
          "La memoria se divide en bancos independientes: mientras uno lee, otro puede estar preparándose. Cada banco es una matriz de filas y columnas; para leer un bit se abre una fila entera y se elige la columna.",
          "8 grupos × 4 bancos"),
        explode: upTo(RAM_ORDER, 3), focus: ["banks"] },
      { title: "Silicio", html: card("04", "El chip y su periferia",
          "La franja central lleva la lógica: decodificadores de dirección, amplificadores que leen la diminuta carga de cada condensador y el circuito de refresco."),
        explode: upTo(RAM_ORDER, 4), focus: ["die"] },
      { title: "Bolas", html: card("05", "Sustrato y bolas",
          "El sustrato reparte las señales hacia 78 bolas de soldadura que, fundidas, sujetan el chip a la placa del módulo."),
        explode: { "*": 1 }, focus: ["balls", "substrate"], view: [0.55, -0.6, 0.9] },
    ],
  },

  "ssd/nand": {
    name: "Chip NAND",
    parent: "ssd",
    parts: ["nand"],
    anchor: "^nand",
    view: [0.5, 0.8, 0.85],
    steps: [
      { title: "Chip NAND", html: intro("ssd", "Un chip de memoria flash",
          "Por fuera, un rectángulo negro. Por dentro, ocho chips de silicio apilados como una escalera, cada uno con más de 200 pisos de celdas.",
          "1 Tb por chip · 8 chips apilados"), explode: {} },
      { title: "Encapsulado", html: card("01", "El encapsulado",
          "Resina que lo sella todo. Debajo hay ocho chips más finos que una hoja de papel."),
        explode: upTo(NAND_ORDER, 1), focus: ["mold"] },
      { title: "Hilos", html: card("02", "Hilos de oro",
          "Cada chip de la pila está desplazado un poco respecto al de abajo: así su fila de contactos queda al aire y se puede soldar un hilo hasta el sustrato."),
        explode: upTo(NAND_ORDER, 2), focus: ["wires"], zoom: 0.85 },
      { title: "Celdas 3D", html: card("03", "Pisos de celdas",
          "Dentro de cada chip, capas alternas de conductor y aislante atravesadas por canales verticales. Cada cruce de canal y piso es una celda que atrapa electrones: así se guardan los bits sin corriente.",
          "200+ pisos · 3 bits por celda (TLC)"),
        explode: upTo(NAND_ORDER, 3), focus: ["array"], zoom: 0.7 },
      { title: "Pila", html: card("04", "Los 8 chips",
          "Apilar chips multiplica la capacidad sin ocupar más superficie en la placa. Entre ellos, una película adhesiva (en blanco) los pega y los aísla."),
        explode: upTo(NAND_ORDER, 4), focus: ["dies"] },
      { title: "Bolas", html: card("05", "Sustrato y bolas",
          "El sustrato lleva las señales de los ocho chips hasta las bolas de soldadura de la base, que conectan con el controlador del SSD."),
        explode: { "*": 1 }, focus: ["balls", "substrate"], view: [0.5, -0.6, 0.9] },
    ],
  },

  "psu/transformer": {
    name: "Transformador",
    parent: "psu",
    parts: ["transformer"],
    zoom: 1.1,
    view: [0.7, 0.55, 1],
    steps: [
      { title: "Transformador", html: intro("psu", "El transformador",
          "No tiene piezas móviles ni electrónica: solo hilo de cobre enrollado y ferrita. Aun así, por él pasan los 850 W de la fuente.",
          "Núcleo de ferrita EE · ~100 kHz"), explode: {} },
      { title: "Núcleo", html: card("01", "El núcleo de ferrita",
          "Dos piezas en forma de E, de cerámica magnética. Encierran el campo magnético para que pase de un devanado al otro sin escaparse."),
        explode: upTo(TR_ORDER, 1), focus: ["core_top", "core_bottom"] },
      { title: "Cinta", html: card("02", "La cinta aislante",
          "Envuelve el conjunto y mantiene los devanados en su sitio. Parece un detalle, pero forma parte del aislamiento de seguridad."),
        explode: upTo(TR_ORDER, 2), focus: ["tape"] },
      { title: "Secundario", html: card("03", "El devanado secundario",
          "Pocas vueltas de lámina de cobre ancha: da poca tensión (12 V) pero mucha corriente, más de 60 A. Por eso el cobre es grueso."),
        explode: upTo(TR_ORDER, 3), focus: ["secondary"] },
      { title: "Aislamiento", html: card("04", "La barrera de aislamiento",
          "Separa los 400 V del lado del enchufe de los 12 V que llegan a tus componentes. Debe aguantar miles de voltios sin dejar pasar ni una chispa."),
        explode: upTo(TR_ORDER, 4), focus: ["insulation"] },
      { title: "Primario", html: card("05", "El devanado primario",
          "Muchas vueltas de hilo fino esmaltado. La corriente que lo atraviesa cambia de sentido cien mil veces por segundo y crea un campo magnético que induce corriente en el secundario.",
          "Relación de vueltas ≈ relación de tensiones"),
        explode: upTo(TR_ORDER, 5), focus: ["primary"] },
      { title: "Carrete", html: card("06", "El carrete",
          "Plástico que da forma a los devanados y lleva los pines que se sueldan a la placa."),
        explode: upTo(TR_ORDER, 6), focus: ["bobbin"] },
      { title: "Despiece", html: card("07", "Todo el transformador",
          "Electricidad → magnetismo → electricidad. Sin contacto entre los dos lados: así la fuente te protege de la red."),
        explode: { "*": 1 }, view: [0.85, 0.5, 1] },
    ],
  },

  "cooler/heatpipe": {
    name: "Heatpipe",
    parent: "cooler",
    parts: ["heatpipes"],
    anchor: "^pipe\\d$",
    zoom: 1.1,
    view: [0.45, 0.3, 1],
    steps: [
      { title: "Heatpipe", html: intro("cooler", "Un heatpipe por dentro",
          "Un tubo de cobre de 6 mm, sellado al vacío, con unas gotas de agua dentro. Mueve el calor mucho mejor que una barra de cobre macizo del mismo tamaño.",
          "Ø 6 mm · agua a baja presión"), explode: {} },
      { title: "Pared", html: card("01", "La pared de cobre",
          "Lo abrimos por la mitad. La pared es fina y está sellada: dentro casi no hay aire, así que el agua hierve a unos 30 °C en lugar de a 100 °C."),
        explode: upTo(HP_ORDER, 1), focus: ["shell_front"] },
      { title: "Mecha", html: card("02", "La mecha sinterizada",
          "Polvo de cobre prensado y horneado contra la pared: una esponja metálica. Por capilaridad, como el agua que sube por un terrón de azúcar, devuelve el líquido a la zona caliente aunque tenga que subir."),
        explode: upTo(HP_ORDER, 2), focus: ["wick_front"] },
      { title: "Vapor", html: card("03", "El canal de vapor",
          "En la base el agua hierve y se lleva el calor; el vapor corre por el centro hacia las aletas (flechas), allí se condensa, suelta el calor y vuelve a bajar por la mecha. Un ciclo continuo sin bomba."),
        explode: upTo(HP_ORDER, 3), focus: ["vapor"] },
      { title: "Despiece", html: card("04", "El ciclo completo",
          "Hervir → viajar como vapor → condensar → volver por la mecha. El mismo truco que usa un frigorífico, pero sin compresor."),
        explode: { "*": 1 }, view: [0.75, 0.35, 1] },
    ],
  },
};

// second batch (GPU, motherboard, fan, PSU, RAM, SSD, CPU lid, cooler base)
import { SUBCOMPONENTS2 } from "./subcomponents2.js";
Object.assign(SUBCOMPONENTS, SUBCOMPONENTS2);

// fourth level: microscopic insides of level-3 parts (cpu/dies/transistor, ram/chip/cell, …)
import { DEEP } from "./deep.js";
Object.assign(SUBCOMPONENTS, DEEP);
import { DEEP2 } from "./deep2.js";
Object.assign(SUBCOMPONENTS, DEEP2);

// one level further: circuit boards and the circuits inside the chips (gate → transistor → crystal)
import { DEEP3 } from "./deep3.js";
Object.assign(SUBCOMPONENTS, DEEP3);
