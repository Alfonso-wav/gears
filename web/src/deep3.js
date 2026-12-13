// One level further: the circuit boards (every PCB opens into a cut-out corner, layer by layer) and the
// circuits inside the chips (core block → logic gate → transistor → silicon crystal).
// Models: blender/deep_builders3.py → deep_pcb / deep_gate / deep_lattice.glb; the rest reuses earlier models.
// `micro: true` makes a level-2 child (a PCB) a microscope dive instead of a stand-in of the same piece.

import { tale, intro } from "./subcomponents2.js";
import { COMPONENTS } from "./components.js";
import { DEEP } from "./deep.js";
import { DEEP2 } from "./deep2.js";

const MICRO = "al microscopio";

// an earlier story under a new parent: same steps, new first card
const reuse = (base, d, introArgs) => ({
  ...base, ...d,
  steps: [{ ...base.steps[0], title: d.name, html: intro(d.parentName, ...introArgs, MICRO) }, ...base.steps.slice(1)],
});

// ------------------------------------------------------------------ circuit boards
const pcb = (comp, where, spec) => tale({
  parent: comp, parentName: COMPONENTS[comp].name, name: "Placa de circuito", micro: true, model: "deep_pcb",
  parts: comp === "motherboard" ? ["pcb", "layer_1", "layer_2", "layer_3"] : ["pcb"],
  view: [0.55, 0.6, 0.9], zoom: 1.2, kicker: "por dentro",
  intro: ["La placa por dentro", `${where} Una PCB no es una lámina verde: es un sándwich de capas de cobre y fibra de vidrio, prensado en caliente. Aquí, un trozo cortado.`, spec],
  order: ["components", "mask", "top", "prepreg_top", "gnd", "core", "power", "prepreg_bottom"],
  steps: [
    ["Componentes", "Los componentes", "Resistencias, condensadores y chips se sueldan encima en un horno: la pasta de soldadura se funde y la tensión superficial los centra solos sobre sus almohadillas."],
    ["Máscara", "Máscara y serigrafía", "Lo verde es un barniz que cubre todo el cobre salvo donde se suelda, para que la soldadura no haga puentes. La serigrafía blanca dice qué va en cada sitio (R12, U3, C7…)."],
    ["Capa 1", "Las pistas", "Cobre de 35 micras grabado con ácido: lo que queda son los cables. Las pistas paralelas forman un bus; las almohadillas doradas son donde se sueldan las patas."],
    ["Prepreg", "El preimpregnado", "Tela de fibra de vidrio empapada en resina a medio curar. Al prensar la placa en caliente se funde y pega las capas entre sí."],
    ["Capa 2", "El plano de tierra", "Una capa de cobre casi entera, conectada a tierra. Cada señal de la capa 1 vuelve por aquí, justo debajo: así las pistas no hacen de antena. Los agujeros dejan pasar las vías sin tocarlas."],
    ["Núcleo", "El núcleo", "Fibra de vidrio tejida en resina epoxi (FR-4): rígido, aislante y capaz de aguantar el calor de la soldadura. Los cilindros claros son los haces de la tela."],
    ["Capa 3", "El plano de alimentación", "Cobre partido en zonas, cada una con un voltaje distinto. Muy cerca del plano de tierra forma un condensador enorme que mantiene la tensión estable."],
    ["Prepreg inf.", "El preimpregnado inferior", "Otra lámina de vidrio y resina que pega la última capa de cobre, la de la cara de abajo."],
    ["Vías", "Las vías", "Agujeros taladrados a través de todo, con las paredes recubiertas de cobre: los ascensores que llevan cada señal de una capa a otra.", { same: true, focus: ["vias"], view: [0.55, 0.3, 1], zoom: 0.55 }],
  ],
  end: ["Despiece", "Toda la placa", "Cobre, vidrio y resina prensados: el cableado de todo el ordenador cabe en milímetro y medio."],
});

// a via of a board, with the substrate's via model (same build-up structure, bigger)
const via = (comp) => tale({
  parent: `${comp}/pcb`, parentName: "Placa de circuito", name: "Vía", parts: ["vias"], model: "sub_cpu_substrate_via",
  view: [0.45, 0.45, 1], kicker: MICRO,
  intro: ["Una vía, cortada", "El camino vertical de una señal a través de la placa. En las placas más densas, las capas exteriores llevan además microvías hechas con láser.", "Ø 0,3 mm · ×100"],
  order: ["bump", "microvias", "buildup_top", "buildup_bottom", "barrel"],
  steps: [
    ["Soldadura", "La soldadura", "Arriba, la bola de soldadura de un chip BGA, apoyada sobre la vía."],
    ["Microvías", "Las microvías", "Taladros cónicos de unas decenas de micras, hechos con láser y rellenos de cobre, apilados para bajar capa a capa."],
    ["Capas sup.", "Las capas de arriba", "Aislante con pistas de cobre: la señal puede desviarse hacia los lados antes de seguir bajando."],
    ["Capas inf.", "Las capas de abajo", "Lo mismo en la otra cara de la placa."],
    ["Vía pasante", "La vía pasante", "Un taladro mecánico que lo atraviesa todo, con las paredes recubiertas de cobre por electrólisis y relleno de resina."],
    ["Núcleo", "El núcleo", "Los haces de fibra de vidrio (los cilindros claros) en resina epoxi.", { same: true, focus: ["core"] }],
  ],
  end: ["Despiece", "Toda la vía", "Una placa base tiene decenas de miles de estas."],
});

const pcbKids = (comp) => ({
  [`${comp}/pcb/via`]: via(comp),
  [`${comp}/pcb/mlcc`]: reuse(DEEP2["cpu/substrate/mlcc"], { parent: `${comp}/pcb`, parentName: "Placa de circuito", name: "Condensador", parts: ["components"] },
    ["Un condensador de la placa", "El cubito color arena: cientos de láminas de metal intercaladas con cerámica.", "MLCC · ×100"]),
  [`${comp}/pcb/plating`]: reuse(DEEP2["cpu/substrate/plating"], { parent: `${comp}/pcb`, parentName: "Placa de circuito", name: "Chapado", parts: ["top"] },
    ["Una almohadilla dorada", "Las almohadillas llevan una piel de oro sobre níquel para que la soldadura agarre aunque la placa lleve meses guardada.", "ENIG · ×5.000"]),
});

// ------------------------------------------------------------------ inside the chips
const gate = (parent, parentName, parts, where) => tale({
  parent, parentName, name: "Puerta lógica", parts, model: "deep_gate", view: [0.45, 0.85, 0.8], zoom: 1.35, kicker: MICRO,
  intro: ["Una puerta lógica", `${where} Están hechos de millones de celdas como esta: una puerta NAND, cuatro transistores que dan 0 solo si las dos entradas valen 1. Con puertas NAND se puede construir cualquier otro circuito.`, "Celda NAND2 · ~0,1 µm² · ×200.000"],
  order: ["metal2", "vias", "metal1", "contacts", "gates", "fins"],
  steps: [
    ["Metal 2", "Entradas y salida", "Las pistas de este piso traen las entradas A y B desde otras puertas y se llevan la salida Y hacia las siguientes."],
    ["Vías", "Las vías", "Pilares que bajan de un piso de metal al de abajo, solo donde hace falta conectar."],
    ["Metal 1", "Alimentación y salida", "Arriba la línea de alimentación (VDD), abajo la de tierra (GND), compartidas por toda la fila de celdas. En cobre, la conexión que une los transistores y forma la salida."],
    ["Contactos", "Los contactos", "Bajan hasta las fuentes y drenadores de los transistores y hasta las dos puertas."],
    ["Puertas", "Las puertas A y B", "Cada línea roja cruza las dos filas de aletas: arriba forma un transistor P y abajo uno N. Con un 1 en la puerta el N conduce y el P no; con un 0, al revés."],
    ["Transistores", "Cuatro transistores", "Arriba, dos P en paralelo: si A o B vale 0, conectan la salida con VDD (1). Abajo, dos N en serie: solo si A y B valen 1 conectan la salida con tierra (0)."],
    ["Pozos", "Pozo N y pozo P", "Los transistores P viven sobre silicio tipo N (azul) y los N sobre silicio tipo P. Una franja aislante separa las dos filas.", { same: true, focus: ["wells"] }],
  ],
  end: ["Despiece", "Toda la puerta", "NAND(A, B) con 4 transistores. Un sumador de 64 bits son unos pocos miles de puertas; un núcleo, cientos de millones."],
});

const T = DEEP["cpu/dies/transistor"], SR = DEEP2["cpu/dies/sram"];
const gateTransistor = (parent) => reuse(T, { parent, parentName: "Puerta lógica", name: "Transistor", parts: ["fins", "gates"],
  model: "sub_cpu_dies_transistor", match: ["substrate"] },
  ["Uno de los cuatro transistores", "Donde una puerta cruza una fila de aletas hay un transistor. De cerca, las aletas son nanoláminas apiladas que la puerta envuelve.", "×1.000.000"]);
const sramOf = (parent, parentName, parts, where) => reuse(SR, { parent, parentName, name: "Celdas SRAM", parts },
  ["Celdas SRAM", `${where} Cada bit lo guardan 6 transistores: no necesita refresco, pero ocupa mucho.`, "6 transistores por bit · ×1.000.000"]);

// the crystal under any transistor
const silicon = (parent, parts = ["source_drain", "sheets"], parentName = "Transistor") => tale({
  parent, parentName, name: "Cristal de silicio", parts, model: "deep_lattice", view: [0.6, 0.55, 0.9], zoom: 1.3, kicker: MICRO,
  intro: ["El cristal de silicio", "Cada átomo de silicio se une a cuatro vecinos compartiendo electrones: una red ordenada, como la del diamante. Esto es la fuente del transistor, «dopada» con fósforo.", "0,54 nm por celda · ×50.000.000"],
  order: ["electrons", "dopants"],
  steps: [
    ["Electrones", "Electrones libres", "Cada átomo de fósforo trae cinco electrones, uno más de los que caben en los enlaces. El sobrante queda suelto y puede moverse por el cristal: eso es lo que conduce la corriente."],
    ["Fósforo", "Los átomos de fósforo", "En la realidad, uno de cada pocos miles (aquí muchos más, para que se vean). Se disparan contra el silicio como iones y luego se calienta para que ocupen el sitio de un átomo de silicio."],
    ["Enlaces", "Los enlaces", "Cada varilla es un par de electrones compartidos entre dos átomos. En el silicio puro todos los electrones están atados a enlaces: por eso, solo, apenas conduce.", { same: true, focus: ["bonds"] }],
    ["Silicio", "Los átomos de silicio", "A un cuarto de nanómetro unos de otros. El canal de un transistor moderno tiene apenas unas decenas de átomos de grosor.", { same: true, focus: ["atoms"] }],
  ],
  end: ["Despiece", "Todo el cristal", "Silicio casi puro más una pizca de fósforo o boro: un material cuya conducción se puede controlar. Sobre esto se construye todo lo demás."],
});

export const DEEP3 = {
  // circuit boards
  "motherboard/pcb": pcb("motherboard", "La placa base tiene 6 u 8 capas de cobre; aquí se ven 4.", "8 capas · 1,6 mm"),
  "gpu/pcb": pcb("gpu", "La placa de la gráfica lleva 12 capas o más: la memoria GDDR necesita pistas muy cuidadas.", "12+ capas · 1,6 mm"),
  "ram/pcb": pcb("ram", "El módulo de memoria es una placa de 8 a 10 capas.", "8–10 capas · 1,2 mm"),
  "ssd/pcb": pcb("ssd", "La placa del SSD M.2 es muy fina y densa.", "6–8 capas · 0,8 mm"),
  "psu/pcb": pcb("psu", "La de la fuente tiene pocas capas pero cobre muy grueso, para corrientes de decenas de amperios.", "2–4 capas · cobre de 70 µm"),
  ...pcbKids("motherboard"), ...pcbKids("gpu"), ...pcbKids("ram"), ...pcbKids("ssd"), ...pcbKids("psu"),

  // core → gate → transistor → crystal
  "cpu/dies/core/gate": gate("cpu/dies/core", "Núcleo", ["alus", "fpu", "frontend", "rename", "loadstore"], "Las ALU, la unidad vectorial, el planificador…"),
  "cpu/dies/core/gate/transistor": gateTransistor("cpu/dies/core/gate"),
  "cpu/dies/core/gate/transistor/silicon": silicon("cpu/dies/core/gate/transistor"),
  "cpu/dies/core/sram": sramOf("cpu/dies/core", "Núcleo", ["l1", "l2"], "Las cachés L1 y L2 del núcleo."),
  "gpu/chip/sm/gate": gate("gpu/chip/sm", "Multiprocesador", ["cores", "tensor", "schedulers", "rt"], "Los núcleos, los planificadores, el núcleo RT…"),
  "gpu/chip/sm/gate/transistor": gateTransistor("gpu/chip/sm/gate"),
  "gpu/chip/sm/gate/transistor/silicon": silicon("gpu/chip/sm/gate/transistor"),
  "gpu/chip/sm/sram": sramOf("gpu/chip/sm", "Multiprocesador", ["l1", "registers"], "La caché L1 y el banco de registros."),

  // every other transistor also opens into its crystal
  "cpu/dies/transistor/silicon": silicon("cpu/dies/transistor"),
  "motherboard/chipset/transistor/silicon": silicon("motherboard/chipset/transistor"),
  "fan/driver/transistor/silicon": silicon("fan/driver/transistor"),
  "ssd/controller/transistor/silicon": silicon("ssd/controller/transistor"),
  "cpu/dies/sram/silicon": silicon("cpu/dies/sram", ["fins"], "Celdas SRAM"),
};
