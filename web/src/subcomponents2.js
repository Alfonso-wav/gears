// Third level, second batch: every remaining part with something worth opening.
// Built with `tale()`: step n removes the first n entries of `order` and focuses the n-th one.
// Models: blender/sub_builders.py (generic generators in sub_generators.py).

import { COMPONENTS } from "./components.js";

const card = (kicker, title, body, spec = "") => `
  <div class="card">
    <div class="kicker">${kicker}</div>
    <h2>${title}</h2>
    <p>${body}</p>
    ${spec ? `<div class="spec">${spec}</div>` : ""}
  </div>`;

export const intro = (parentName, name, body, spec, kicker = "por dentro") => `
  <div class="card">
    <button class="back-inline" data-back>← Volver a ${parentName.toLowerCase()}</button>
    <div class="kicker">${parentName} · ${kicker}</div>
    <h2>${name}</h2>
    <p>${body}</p>
    ${spec ? `<div class="spec">${spec}</div>` : ""}
  </div>`;

const pad = (n) => String(n).padStart(2, "0");

/**
 * parent, name, parts, anchor?, match?, view, zoom?
 * intro: [heading, body, spec]
 * order: part ids in the order they come off
 * steps: [rail title, heading, body, { focus?, spec?, view?, zoom?, explode? }] — one per entry of `order`
 *        (a step may also reuse the previous explode with `{ same: true }`)
 * end:   [rail title, heading, body, { view? }] — everything apart
 */
export function tale(d) {
  const pn = d.parentName ?? COMPONENTS[d.parent].name;
  const steps = [{ title: d.name, html: intro(pn, d.intro[0], d.intro[1], d.intro[2], d.kicker), explode: {} }];
  let n = 0;
  d.steps.forEach(([title, head, body, o = {}], i) => {
    if (!o.same) n++;
    const explode = o.explode ?? Object.fromEntries(d.order.slice(0, n).map((id) => [id, 1]));
    steps.push({ title, html: card(pad(i + 1), head, body, o.spec), explode, focus: o.focus ?? [d.order[n - 1]],
      ...(o.view && { view: o.view }), ...(o.zoom && { zoom: o.zoom }) });
  });
  if (d.end) {
    const [title, head, body, o = {}] = d.end;
    steps.push({ title, html: card(pad(steps.length), head, body), explode: { "*": 1 }, ...(o.view && { view: o.view }) });
  }
  const { intro: _i, order: _o, steps: _s, end: _e, parentName: _p, kicker: _k, ...rest } = d;
  return { ...rest, steps };
}

// shared wording for the same kind of thing in different places
const FLIP = {
  caps: ["Condensadores", "Condensadores del sustrato", "Pequeños depósitos de energía junto al chip: cuando la carga sube de golpe, la corriente sale de aquí antes de que llegue de la fuente."],
  die: ["Silicio", "El chip de silicio", "Una lámina de silicio de menos de un milímetro. Va soldado boca abajo («flip-chip»): sus transistores miran hacia el sustrato, no hacia el disipador."],
  underfill: ["Underfill", "El underfill", "Una resina que rellena el hueco entre chip y sustrato. Sin ella, al calentarse y enfriarse miles de veces, las soldaduras acabarían rompiéndose."],
  bumps: ["Bumps", "Los bumps", "Miles de soldaduras diminutas, cada una más fina que un pelo. Son a la vez el pegamento, el cable de datos y la entrada de energía del chip."],
  balls: ["BGA", "Sustrato y bolas", "El sustrato reparte las conexiones del chip hacia una rejilla de bolas de soldadura que se funden sobre la placa.", { focus: ["balls", "substrate"], view: [0.55, -0.6, 0.9] }],
};
const WIRE = {
  mold: ["Encapsulado", "El encapsulado", "Resina epoxi negra que protege el silicio de la luz, la humedad y los golpes."],
  wires: ["Hilos", "Hilos de oro", "Más finos que un pelo. Una máquina los suelda uno a uno entre las almohadillas del chip y el sustrato.", { zoom: 0.85 }],
  balls: ["BGA", "Sustrato y bolas", "El sustrato lleva cada señal desde los hilos hasta una bola de soldadura de la base.", { focus: ["balls", "substrate"], view: [0.55, -0.6, 0.9] }],
};
const LEAD = {
  mold: ["Encapsulado", "El encapsulado", "Plástico negro moldeado alrededor de todo. Lo que ves por fuera es solo la carcasa."],
  wires: ["Hilos", "Hilos de unión", "Unen el chip con las patillas. Cuanta más corriente, más gruesos: en los de potencia son de aluminio y del grosor de un cabello largo.", { zoom: 0.85 }],
};
const PHASE_ORDER = ["core_top", "strap", "mos_mold", "mos_clip", "mos_dies"];
const phase = (parent, where, phases, amps) => tale({
  parent, name: "Fase VRM", parts: ["vrm"], anchor: "^choke\\d+$", match: ["core_top", "strap", "core_bottom"],
  view: [0.55, 0.85, 0.8],
  intro: ["Una fase de alimentación",
    `Cada bobina con su «power stage» al lado es una fase. ${where} lleva ${phases}, y trabajan por turnos para dar más corriente con menos calor.`,
    `~${amps} A por fase · ~500 kHz`],
  order: PHASE_ORDER,
  steps: [
    ["Ferrita", "El núcleo de ferrita", "Una cerámica magnética. Guarda energía en forma de campo magnético durante una fracción de microsegundo y la suelta suavizada.", { focus: ["core_top", "core_bottom"] }],
    ["Pletina", "La pletina de cobre", "En vez de muchas vueltas de hilo, una sola pletina gruesa: por aquí pasan decenas de amperios y cualquier resistencia sería calor."],
    ["Power stage", "El power stage", "Un encapsulado de 5 × 6 mm con todo lo necesario para conmutar: dos MOSFET y su driver."],
    ["Clip", "El puente de cobre", "En lugar de hilos, una pieza de cobre soldada encima de los chips. Aguanta mucha más corriente y ayuda a sacar el calor."],
    ["MOSFET", "MOSFET y driver", "El MOSFET pequeño conecta a 12 V, el grande a tierra; el driver (azul) los alterna medio millón de veces por segundo. La bobina convierte esos pulsos en una tensión estable de ~1 V."],
  ],
  end: ["Despiece", "Toda la fase", "Pulsos de 12 V → bobina → ~1 V limpio. El controlador PWM decide cuántas fases trabajan en cada momento."],
});

export const SUBCOMPONENTS2 = {
  // ------------------------------------------------------------------ GPU
  "gpu/chip": tale({
    parent: "gpu", name: "Chip gráfico", parts: ["gpu_chip"], view: [0.55, 0.85, 0.8],
    intro: ["El chip gráfico por dentro", "Un chip de 22 × 18 mm sobre un sustrato del tamaño de un sello. Aquí se calcula cada píxel de cada fotograma.", "~400 mm² · 76.000 millones de transistores"],
    order: ["caps", "blocks", "die", "underfill", "bumps", "balls"],
    steps: [
      FLIP.caps,
      ["Plano", "Clusters y núcleos", "Seis grandes bloques (GPC), cada uno con 8 multiprocesadores (en azul) de 128 núcleos. En el centro, la caché L2 (morado); en los bordes, los controladores de memoria (dorado) que hablan con la VRAM.", { spec: "6 GPC × 8 SM × 128 núcleos" }],
      FLIP.die, FLIP.underfill, FLIP.bumps, FLIP.balls,
    ],
    end: ["Despiece", "Todo el chip", "Silicio → bumps → sustrato → bolas → placa. La misma idea que una CPU, pero con miles de núcleos sencillos en vez de unos pocos complejos."],
  }),
  "gpu/vram": tale({
    parent: "gpu", name: "Chip GDDR", parts: ["vram"], anchor: "^vram\\d$", view: [0.55, 0.85, 0.8],
    intro: ["Un chip de memoria GDDR", "Memoria gráfica: como la RAM del ordenador, pero diseñada para mover muchos más datos por segundo a costa de consumir más.", "2 GB · ~21 Gb/s por pin"],
    order: ["mold", "wires", "pattern", "die", "balls"],
    steps: [WIRE.mold, WIRE.wires,
      ["Bancos", "Los 16 bancos", "Cada banco es una matriz de condensadores diminutos: cargado = 1, descargado = 0. La franja central lleva la lógica que los lee y los refresca."],
      ["Silicio", "El chip", "Un solo chip de silicio pegado al sustrato. Los contactos de los bordes son por donde salen los datos, 32 bits a la vez."],
      WIRE.balls],
    end: ["Despiece", "Todo el chip", "Ocho de estos rodean el procesador gráfico: juntos dan casi 1 TB/s."],
  }),
  "gpu/vrm": phase("gpu", "La gráfica", "10 fases", 40),
  "gpu/heatsink": tale({
    parent: "gpu", name: "Cámara de vapor", parts: ["heatsink"], anchor: "^hs_base$", view: [0.55, 0.7, 0.9],
    intro: ["La cámara de vapor", "La base del disipador no es cobre macizo: es una caja plana y hueca con agua dentro. Un heatpipe aplastado en dos dimensiones.", "30 × 50 × 3 mm · agua al vacío"],
    order: ["top_plate", "wick_top", "vapor", "pillars", "bottom_plate"],
    steps: [
      ["Tapa", "La placa superior", "Aquí se sueldan los heatpipes y las aletas. Es la zona «fría»: donde el vapor suelta su calor."],
      ["Mecha", "La mecha superior", "Polvo de cobre sinterizado. Cuando el vapor se condensa, el agua líquida empapa la mecha y baja por ella."],
      ["Vapor", "El vapor", "Encima del chip el agua hierve y el vapor se expande en todas direcciones (flechas): así el calor de un punto se reparte por toda la placa."],
      ["Columnas", "Las columnas", "Mantienen la caja abierta: sin ellas, el vacío del interior aplastaría las paredes. También devuelven agua por capilaridad."],
      ["Base", "La placa inferior", "Toca el chip a través de la pasta térmica. Su lado de dentro también lleva mecha.", { focus: ["bottom_plate", "wick_bottom"] }],
    ],
    end: ["Despiece", "Toda la cámara", "Hervir en el centro, condensar en los bordes, volver por la mecha. Sin bombas ni motores."],
  }),
  "gpu/port": tale({
    parent: "gpu", name: "Puerto DisplayPort", parts: ["bracket"], anchor: "^port\\d$", view: [0.85, 0.6, 0.8],
    intro: ["Un puerto DisplayPort", "Por aquí sale la imagen hacia el monitor: hasta 80 Gb/s por cuatro pares de cables.", "20 contactos · DP 2.1"],
    order: ["shell_top", "contacts", "shell_bottom"],
    steps: [
      ["Carcasa", "La carcasa metálica", "Guía el conector, lo sujeta con dos lengüetas de resorte y hace de escudo contra interferencias."],
      ["Contactos", "Los 20 contactos", "Diez arriba y diez abajo de la lengüeta de plástico. Ocho forman los cuatro carriles de datos de alta velocidad, en pares; el resto, control y alimentación."],
      ["Base", "Cuerpo y base", "La parte de atrás sujeta los contactos y los dobla hacia abajo, hasta la placa de la gráfica.", { focus: ["shell_bottom", "housing"] }],
    ],
    end: ["Despiece", "Todo el puerto", "Plástico para aislar, oro para contactar y metal para blindar."],
  }),

  // ------------------------------------------------------------------ motherboard
  "motherboard/socket": tale({
    parent: "motherboard", name: "Zócalo LGA", parts: ["socket"], view: [0.5, 0.85, 0.8],
    intro: ["El zócalo por dentro", "Un marco de plástico con más de mil muelles metálicos microscópicos. Cada uno tiene que tocar su contacto de la CPU con la fuerza justa.", "LGA · ~1.700 contactos"],
    order: ["cap", "contacts", "balls"],
    steps: [
      ["Tapa", "La tapa protectora", "Viene puesta de fábrica y se quita al montar la CPU. Protege los pines, que se doblan con solo mirarlos, y sirve para que la máquina coloque el zócalo."],
      ["Pines", "Los pines de resorte", "Láminas metálicas dobladas con punta dorada. Al cerrar la palanca, la CPU las aplasta y cada una hace contacto con su almohadilla.", { zoom: 0.8 }],
      ["Bolas", "Bolas de soldadura", "Por debajo, cada pin acaba en una bola de soldadura fundida sobre la placa base.", { view: [0.5, -0.6, 0.9] }],
    ],
    end: ["Despiece", "Todo el zócalo", "Un adaptador mecánico: convierte la presión de la palanca en mil conexiones eléctricas."],
  }),
  "motherboard/retention": tale({
    parent: "motherboard", name: "Mecanismo de retención", parts: ["retention"], view: [0.6, 0.75, 0.9],
    intro: ["El mecanismo de retención", "Aprieta la CPU contra los pines con unos 50 kg de fuerza, repartidos por igual en toda la superficie.", "Acero · ~500 N"],
    order: ["screws", "load_plate", "lever", "backplate"],
    steps: [
      ["Tornillos", "Los tornillos", "Atraviesan la placa base y unen el bastidor de arriba con la placa trasera de abajo."],
      ["Placa", "La placa de presión", "Se apoya en el borde de la tapa de la CPU. La ventana central deja pasar el disipador."],
      ["Palanca", "La palanca", "Un brazo con una leva: al bajarlo, empuja la placa hacia abajo y la engancha. Es la única pieza que mueves al montar el procesador."],
      ["Trasera", "La placa trasera", "Por detrás de la placa base. Sin ella, la fuerza doblaría la placa base y algunos pines dejarían de hacer contacto.", { view: [0.6, -0.5, 0.9] }],
    ],
    end: ["Despiece", "Todo el mecanismo", "Bastidor, placa, palanca y contraplaca: una prensa en miniatura."],
  }),
  "motherboard/vrm": phase("motherboard", "La placa base", "15 fases para la CPU", 60),
  "motherboard/chipset": tale({
    parent: "motherboard", name: "Chipset", parts: ["chipset"], view: [0.55, 0.85, 0.8],
    intro: ["El chipset por dentro", "Un chip más pequeño y tranquilo que la CPU, conectado a ella por un enlace PCIe. Todo lo «lento» pasa por aquí.", "~6 W · enlace x4 con la CPU"],
    order: ["caps", "blocks", "die", "underfill", "bumps", "balls"],
    steps: [FLIP.caps,
      ["Bloques", "Los bloques", "Controladores de USB, SATA, red y audio, más un conmutador PCIe (la franja dorada) que reparte las líneas entre ranuras y M.2."],
      FLIP.die, FLIP.underfill, FLIP.bumps, FLIP.balls],
    end: ["Despiece", "Todo el chipset", "Un repartidor: convierte una conexión rápida con la CPU en muchas más lentas."],
  }),
  "motherboard/pcie": tale({
    parent: "motherboard", name: "Ranura PCIe", parts: ["pcie"], anchor: "^pcie\\d*$", view: [0.45, 0.5, 1], zoom: 1.2,
    intro: ["Una ranura PCIe x16", "Aquí se pincha la gráfica. Por dentro solo hay muelles de metal: toda la inteligencia está en los chips de cada lado.", "164 contactos · PCIe 5.0 ≈ 64 GB/s"],
    order: ["housing_front", "housing_back", "latch", "contacts"],
    steps: [
      ["Frontal", "La carcasa (delante)", "Plástico de alta temperatura, porque se suelda a la placa a más de 240 °C. La abrimos por la mitad."],
      ["Trasera", "La carcasa (detrás)", "El tabique (la «llave») hace que la tarjeta solo entre en la posición correcta."],
      ["Pestillo", "El pestillo", "Engancha la muesca de la tarjeta para que no se salga con su propio peso."],
      ["Contactos", "Los contactos", "Dos filas de muelles enfrentados que pellizcan los dedos dorados de la tarjeta. Cada carril de datos usa cuatro: un par para enviar y otro para recibir.", { zoom: 0.8 }],
    ],
    end: ["Despiece", "Toda la ranura", "Plástico, muelles y una llave: el resto es la tarjeta."],
  }),
  "motherboard/dimm": tale({
    parent: "motherboard", name: "Ranura DIMM", parts: ["dimm"], anchor: "^slot\\d$", view: [0.45, 0.5, 1], zoom: 1.25,
    intro: ["Una ranura de memoria", "288 muelles en fila, pegados al zócalo de la CPU: las pistas a la RAM tienen que ser lo más cortas posible.", "DDR5 · 288 contactos"],
    order: ["housing_front", "housing_back", "latch", "contacts"],
    steps: [
      ["Frontal", "La carcasa (delante)", "La abrimos por la mitad para ver dentro."],
      ["Trasera", "La carcasa (detrás)", "El tabique descentrado encaja con la muesca del módulo: DDR4 y DDR5 la tienen en sitios distintos, así que no se pueden confundir."],
      ["Pestillos", "Los pestillos", "Uno en cada extremo. Al presionar el módulo se cierran solos con un clic."],
      ["Contactos", "Los contactos", "144 por cada lado. Cada uno lleva una señal distinta: datos, direcciones, reloj o alimentación.", { zoom: 0.8 }],
    ],
    end: ["Despiece", "Toda la ranura", "Un pasillo de muelles para que el módulo hable con la CPU."],
  }),
  "motherboard/bios": tale({
    parent: "motherboard", name: "Chip BIOS", parts: ["bios"], anchor: "^bios_chip$", view: [0.55, 0.85, 0.8],
    intro: ["El chip de la BIOS", "Una memoria flash de 32 MB con el firmware UEFI: lo primero que lee la CPU al encenderse.", "SPI flash · 256 Mbit · 8 patillas"],
    order: ["mold", "wires", "die"],
    steps: [LEAD.mold, LEAD.wires,
      ["Silicio", "Memoria flash", "Como la de un SSD, pero diminuta y sencilla. Guarda el firmware aunque se quede sin pila: por eso al actualizar la BIOS se reescribe este chip."]],
    end: ["Despiece", "Todo el chip", "8 patillas: alimentación, tierra, reloj, selección y cuatro líneas de datos."],
  }),
  "motherboard/cmos": tale({
    parent: "motherboard", name: "Pila CMOS", parts: ["bios"], anchor: "^cmos", view: [0.5, 0.75, 0.9],
    intro: ["La pila de botón", "Mantiene el reloj en hora y guarda los ajustes de la BIOS cuando el ordenador está desenchufado. Dura años porque apenas gasta.", "CR2032 · 3 V · 225 mAh"],
    order: ["cap", "gasket", "anode", "separator", "cathode"],
    steps: [
      ["Tapa", "La tapa negativa (−)", "La cara pequeña. Toca el ánodo de litio por dentro."],
      ["Junta", "La junta", "Un anillo de plástico que sella la pila y separa las dos caras metálicas para que no haya cortocircuito."],
      ["Litio", "El ánodo de litio", "Un disco de litio metálico. Al descargarse, cada átomo suelta un electrón que sale por el circuito."],
      ["Separador", "El separador", "Deja pasar los iones de litio pero no los electrones: así los electrones tienen que dar la vuelta por fuera, alimentando el reloj."],
      ["Cátodo", "El cátodo", "Dióxido de manganeso. Recibe los iones y los electrones al otro lado. La diferencia entre litio y manganeso da los 3 V."],
    ],
    end: ["Despiece", "Toda la pila", "Química en 3 mm de grosor: suficiente para años de reloj."],
  }),

  // ------------------------------------------------------------------ fan
  "fan/bearing": tale({
    parent: "fan", name: "Rodamiento", parts: ["bearing"], view: [0.45, 0.35, 1], zoom: 1.1,
    intro: ["Rodamiento de fluido", "El eje no toca el casquillo: gira sobre una película de aceite de unas micras. Por eso es silencioso y dura decenas de miles de horas.", "FDB · ~50.000 h"],
    order: ["sleeve_front", "oil", "shaft", "retainer", "thrust"],
    steps: [
      ["Casquillo", "El casquillo", "Bronce sinterizado, poroso, empapado en aceite. Lo abrimos por la mitad: en su pared interior hay surcos en espiga."],
      ["Aceite", "La película de aceite", "Al girar, los surcos empujan el aceite hacia el centro y crean presión: el eje queda flotando sin rozar metal con metal."],
      ["Eje", "El eje", "Acero pulido, unido al rotor. Es lo único que gira."],
      ["Anillo", "El anillo de retención", "Impide que el eje se salga hacia arriba cuando el ventilador empuja aire."],
      ["Empuje", "La placa de empuje", "En la punta del eje: soporta el peso del rotor cuando el ventilador está tumbado."],
    ],
    end: ["Despiece", "Todo el rodamiento", "Aceite + surcos = el eje flota. Sin bolas ni ruido."],
  }),
  "fan/stator": tale({
    parent: "fan", name: "Estátor", parts: ["stator"], view: [0.55, 0.8, 0.85],
    intro: ["El estátor por dentro", "La parte fija del motor: cuatro electroimanes que, encendidos por turnos, hacen girar el rotor.", "4 polos · 12 V"],
    order: ["insulator_top", "coils", "insulator_bottom"],
    steps: [
      ["Aislante", "El aislante superior", "Plástico entre el hilo y el acero: el barniz del hilo es finísimo y un roce lo pelaría."],
      ["Bobinas", "Las bobinas", "Hilo de cobre esmaltado, cientos de vueltas por polo. Cuando pasa corriente, cada bobina se convierte en un imán con norte y sur."],
      ["Aislante", "El aislante inferior", "La otra mitad del aislamiento, por debajo."],
    ],
    end: ["Despiece", "Estátor y chapas", "El núcleo son chapas de acero apiladas (alternadas en dos tonos), no un bloque macizo: así se pierden menos energía y calor por corrientes parásitas.", { view: [0.7, 0.45, 1] }],
  }),
  "fan/magnet": tale({
    parent: "fan", name: "Imán", parts: ["magnet"], view: [0.55, 0.8, 0.85],
    intro: ["El imán del rotor", "Un anillo de ferrita magnetizado en franjas: ocho polos alternos, norte y sur.", "Ferrita · 8 polos"],
    order: ["cup", "poles_n"],
    steps: [
      ["Vaso", "El vaso de acero", "Rodea el imán por fuera. Cierra el campo magnético para que no se escape hacia fuera y empuje más fuerte hacia las bobinas."],
      ["Polos", "Norte y sur", "En azul los polos norte, en gris los sur. Las bobinas del estátor los atraen y repelen por turnos: el rotor gira persiguiendo un campo que nunca alcanza.", { focus: ["poles_n", "poles_s"] }],
    ],
    end: ["Despiece", "Todo el imán", "Un solo anillo con ocho imanes dentro. No necesita corriente: el trabajo lo hacen las bobinas."],
  }),
  "fan/led": tale({
    parent: "fan", name: "LEDs", parts: ["led"], view: [0.4, 0.95, 0.6],
    intro: ["El anillo de LEDs", "Dieciséis LEDs direccionables bajo un difusor. Cada uno puede mostrar cualquiera de 16 millones de colores.", "16 LEDs · 24 bits de color"],
    order: ["diffuser", "dies", "leds"],
    steps: [
      ["Difusor", "El difusor", "Plástico translúcido que mezcla la luz de cada LED para que se vea un anillo continuo y no puntos."],
      ["Chips", "Rojo, verde, azul… y un chip", "Cada LED lleva tres emisores diminutos y un pequeño controlador. Mezclando los tres colores con distinta intensidad sale cualquier color.", { focus: ["dies"], zoom: 0.6 }],
      ["Encapsulado", "Los encapsulados", "Cada controlador lee su color de la señal de datos y pasa el resto al siguiente LED: por eso basta un cable para controlarlos todos."],
    ],
    end: ["Despiece", "Todo el anillo", "Tira flexible + 16 LEDs + difusor = efectos de luz."],
  }),
  "fan/driver": tale({
    parent: "fan", name: "Chip controlador", parts: ["driver"], anchor: "^driver_ic$", view: [0.55, 0.85, 0.8],
    intro: ["El chip controlador del motor", "Un chip de 4 × 3 mm que decide qué bobina se enciende en cada instante.", "QFN · 12 V · PWM"],
    order: ["mold", "wires", "die"],
    steps: [LEAD.mold, LEAD.wires,
      ["Silicio", "El chip", "Lee el sensor Hall para saber dónde está el imán, enciende la bobina adecuada y ajusta la velocidad según la señal PWM de la placa base. También avisa de la velocidad real (tacómetro)."]],
    end: ["Despiece", "Todo el chip", "El encapsulado QFN lleva una almohadilla metálica debajo que se suelda a la placa para disipar el calor."],
  }),

  // ------------------------------------------------------------------ PSU
  "psu/emi": tale({
    parent: "psu", name: "Bobina EMI", parts: ["emi"], anchor: "^emi_choke", view: [0.55, 0.85, 0.8],
    intro: ["La bobina de modo común", "Dos devanados en el mismo anillo de ferrita. Deja pasar la corriente del enchufe y frena el ruido de alta frecuencia.", "Ferrita · 2 devanados"],
    order: ["winding_b", "winding_a"],
    steps: [
      ["Devanado 2", "El devanado del neutro", "Lleva la corriente de vuelta. Va enrollado en la otra mitad del anillo, en sentido contrario."],
      ["Devanado 1", "El devanado de la fase", "Lleva la corriente de ida. Como ida y vuelta se cancelan en el núcleo, la corriente útil pasa sin notar la bobina…"],
    ],
    end: ["Despiece", "El núcleo", "…pero el ruido que va en el mismo sentido por los dos cables no se cancela: el núcleo lo frena y lo convierte en un poco de calor.", { view: [0.6, 0.7, 0.9] }],
  }),
  "psu/pfcchoke": tale({
    parent: "psu", name: "Bobina PFC", parts: ["pfc"], anchor: "^pfc_choke$", view: [0.55, 0.85, 0.8],
    intro: ["La bobina del PFC", "El corazón del circuito que sube la tensión a ~400 V y hace que la fuente tome la corriente de la red de forma «limpia».", "Polvo de hierro · ~400 µH"],
    order: ["winding_a", "coating"],
    steps: [
      ["Devanado", "El devanado", "Hilo grueso esmaltado: por aquí pasa toda la potencia de la fuente."],
      ["Recubrimiento", "El recubrimiento", "Pintura epoxi que protege el hilo de los bordes del núcleo y aísla."],
    ],
    end: ["Despiece", "El núcleo", "Polvo de hierro prensado: guarda energía en cada ciclo de conmutación y la suelta hacia el condensador grande.", { view: [0.6, 0.7, 0.9] }],
  }),
  "psu/bulkcap": tale({
    parent: "psu", name: "Condensador de entrada", parts: ["pfc"], anchor: "^bulk_cap", view: [0.6, 0.45, 1],
    intro: ["El condensador grande", "Guarda la energía a ~400 V entre ciclo y ciclo de la red. Es la pieza peligrosa: puede seguir cargado mucho después de desenchufar.", "470 µF · 420 V"],
    order: ["sleeve", "can", "roll", "seal"],
    steps: [
      ["Funda", "La funda de PVC", "Aísla el bote y lleva las especificaciones impresas."],
      ["Bote", "El bote de aluminio", "Las muescas de la tapa son una válvula: si el condensador falla y se hincha, se abre por ahí en vez de explotar."],
      ["Rollo", "El rollo de láminas", "Dos tiras de aluminio separadas por papel empapado en electrolito, enrolladas muchas veces. Desenrolladas medirían más de un metro: cuanta más superficie, más carga cabe.", { spec: "ánodo · papel · cátodo · papel …" }],
      ["Tapón", "El tapón de goma", "Sella el electrolito por abajo. Con los años se seca: por eso los condensadores son lo primero que envejece en una fuente."],
    ],
    end: ["Despiece", "Todo el condensador", "Dos láminas, un papel y un líquido: un depósito de energía.", { view: [0.7, 0.35, 1] }],
  }),
  "psu/bridge": tale({
    parent: "psu", name: "Puente rectificador", parts: ["pfc"], anchor: "^bridge$", view: [0.5, 0.75, 0.9],
    intro: ["El puente rectificador", "Cuatro diodos en un solo encapsulado. Convierten la corriente alterna del enchufe, que cambia de sentido 50 veces por segundo, en corriente de un solo sentido.", "4 diodos · 10 A · 600 V"],
    order: ["mold", "wires", "die"],
    steps: [LEAD.mold, LEAD.wires,
      ["Diodos", "Los cuatro diodos", "Cada diodo deja pasar la corriente en un solo sentido. Colocados en rombo, dan la vuelta a los semiciclos negativos: la corriente siempre sale por el mismo lado."]],
    end: ["Despiece", "Todo el puente", "Va atornillado a un disipador: cada diodo pierde algo de energía en forma de calor."],
  }),
  "psu/mosfet": tale({
    parent: "psu", name: "MOSFET", parts: ["heatsinks"], anchor: "^mosfet\\d$", view: [0.55, 0.7, 0.9],
    intro: ["Un MOSFET de potencia", "Un interruptor sin partes móviles que se abre y se cierra cientos de miles de veces por segundo con 400 V.", "TO-247 · 650 V · 60 A"],
    order: ["mold", "wires", "die"],
    steps: [LEAD.mold, LEAD.wires,
      ["Silicio", "El chip", "Millones de transistores en paralelo en una sola pieza de silicio. La patilla central (puerta) decide si conduce o no; las otras dos llevan la corriente."]],
    end: ["Despiece", "Todo el MOSFET", "La lengüeta de cobre con el agujero se atornilla al disipador: por ahí sale el calor."],
  }),
  "psu/outcap": tale({
    parent: "psu", name: "Condensador de salida", parts: ["outputs"], anchor: "^out_cap\\d$", view: [0.6, 0.45, 1],
    intro: ["Un condensador de salida", "Pequeño pero con mucha capacidad: alisa los 12 V que llegan a tus componentes.", "1000 µF · 16 V · baja ESR"],
    order: ["sleeve", "can", "roll", "seal"],
    steps: [
      ["Funda", "La funda", "Aislante y con la polaridad marcada: al revés, un electrolítico se estropea."],
      ["Bote", "El bote", "Aluminio con válvula en la tapa."],
      ["Rollo", "El rollo", "Las mismas láminas que el grande, pero para baja tensión: el aislante es más fino y cabe mucha más capacidad en poco espacio."],
      ["Tapón", "El tapón", "Goma que sella el electrolito."],
    ],
    end: ["Despiece", "Todo el condensador", "Seis de estos absorben el rizado que deja la conmutación.", { view: [0.7, 0.35, 1] }],
  }),

  // ------------------------------------------------------------------ RAM, SSD, CPU, cooler
  "ram/pmic": tale({
    parent: "ram", name: "PMIC", parts: ["pmic"], anchor: "^pmic$", view: [0.55, 0.85, 0.8],
    intro: ["El PMIC", "Un regulador de voltaje en el propio módulo: recibe 5 V de la placa y genera las tensiones exactas que necesitan los chips de memoria.", "QFN · 5 V → 1,1 V"],
    order: ["mold", "wires", "die"],
    steps: [LEAD.mold, LEAD.wires,
      ["Silicio", "El chip", "Conmutadores, sensores de temperatura y corriente, y un pequeño controlador que habla con la placa base. Al estar al lado de la memoria, la tensión llega más limpia."]],
    end: ["Despiece", "Todo el PMIC", "La almohadilla de cobre de debajo se suelda a la placa del módulo para sacar el calor."],
  }),
  "ram/light": tale({
    parent: "ram", name: "Barra de luz", parts: ["light"], view: [0.35, 0.7, 1], zoom: 1.4,
    intro: ["La barra de luz", "Catorce LEDs RGB bajo un difusor. Puramente estética: no hace nada por la memoria.", "14 LEDs direccionables"],
    order: ["diffuser", "dies", "leds"],
    steps: [
      ["Difusor", "El difusor", "Plástico lechoso que convierte catorce puntos en una franja de luz uniforme."],
      ["Chips", "Rojo, verde, azul", "Cada LED tiene tres emisores y un controlador. La placa base le manda el color por un solo cable de datos.", { focus: ["dies"], zoom: 0.5 }],
      ["Encapsulado", "Los LEDs", "Cada uno se queda con su color y reenvía el resto al siguiente."],
    ],
    end: ["Despiece", "Toda la barra", "Una tira de LEDs, igual que la del ventilador pero recta."],
  }),
  "ssd/controller": tale({
    parent: "ssd", name: "Controlador", parts: ["controller"], view: [0.55, 0.85, 0.8],
    intro: ["El controlador del SSD", "Un pequeño ordenador completo: varios núcleos ARM, un motor de corrección de errores y ocho canales hacia la memoria flash.", "4 núcleos · 8 canales · PCIe 4.0"],
    order: ["mold", "blocks", "die", "underfill", "bumps", "balls"],
    steps: [
      ["Encapsulado", "El encapsulado", "Resina sobre el chip. Debajo hay un chip flip-chip, como el de una CPU en pequeño."],
      ["Bloques", "Núcleos, ECC y canales", "Los núcleos (azul) ejecutan el firmware; el bloque morado corrige los errores de la flash, que los tiene a menudo; los ocho bloques de abajo hablan con los chips NAND en paralelo."],
      FLIP.die, FLIP.underfill, FLIP.bumps, FLIP.balls],
    end: ["Despiece", "Todo el controlador", "El cerebro del SSD: sin él, la memoria flash sería solo un montón de celdas sin orden."],
  }),
  "ssd/dram": tale({
    parent: "ssd", name: "Caché DRAM", parts: ["dram"], view: [0.55, 0.85, 0.8],
    intro: ["La caché DRAM", "Un chip de memoria RAM normal, de 1 GB, solo para el controlador.", "DDR4 · 1 GB"],
    order: ["mold", "wires", "pattern", "die", "balls"],
    steps: [WIRE.mold, WIRE.wires,
      ["Bancos", "Los bancos", "Guarda la tabla que traduce «el archivo X» a «la celda Y de la flash». Unos 1 GB de tabla por cada TB de disco."],
      ["Silicio", "El chip", "Si se va la luz de golpe, lo que haya aquí se pierde: por eso el controlador copia la tabla a la flash a menudo."],
      WIRE.balls],
    end: ["Despiece", "Todo el chip", "La misma tecnología que tu RAM, al servicio del SSD."],
  }),
  "cpu/ihs": tale({
    parent: "cpu", name: "Tapa IHS", parts: ["ihs"], view: [0.55, 0.85, 0.8],
    intro: ["La tapa por dentro", "Parece una chapa plateada, pero es un bloque de cobre con tres recubrimientos distintos, cada uno con su función.", "Cobre niquelado · ~3 mm"],
    order: ["nickel", "gold", "sealant"],
    steps: [
      ["Níquel", "El niquelado", "Una capa de micras que protege el cobre de la oxidación. Por eso la tapa es plateada y no rojiza."],
      ["Oro", "Las zonas doradas", "Por dentro, justo encima de cada chip. El indio no se suelda bien al níquel, pero sí al oro: es el punto de unión de la soldadura térmica.", { view: [0.5, -0.6, 0.9] }],
      ["Sellado", "El adhesivo", "Un cordón de silicona pega el borde de la tapa al sustrato y deja respirar el interior.", { view: [0.5, -0.6, 0.9] }],
    ],
    end: ["Despiece", "El cuerpo de cobre", "Cobre macizo: conduce el calor casi el doble que el aluminio. El hueco de debajo deja sitio a los chips.", { view: [0.6, -0.4, 1] }],
  }),
  "cooler/coldplate": tale({
    parent: "cooler", name: "Base de cobre", parts: ["coldplate"], view: [0.55, 0.75, 0.9],
    intro: ["La base del disipador", "Una placa de cobre con tres surcos donde encajan los heatpipes, aplastados para tocar la mayor superficie posible.", "40 × 40 mm · cobre"],
    order: ["pipes", "solder", "mirror"],
    steps: [
      ["Heatpipes", "Los heatpipes aplastados", "En la base los tubos se prensan hasta quedar planos: así cada uno toca la placa en toda su anchura."],
      ["Soldadura", "La soldadura", "Une tubos y placa. Cualquier hueco de aire entre ellos sería una barrera para el calor."],
      ["Pulido", "La superficie pulida", "La cara que toca la CPU se pule hasta casi brillar y se niquela: cuanto más plana, menos pasta térmica hace falta.", { view: [0.5, -0.6, 0.9] }],
    ],
    end: ["Despiece", "Toda la base", "CPU → pasta → base pulida → cobre → soldadura → heatpipes."],
  }),
};
