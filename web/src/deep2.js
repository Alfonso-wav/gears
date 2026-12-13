// Fourth level, second batch: shared microscopic models (blender/deep_builders2.py → public/models/deep_<name>.glb).
// One factory per phenomenon; each call places it under a different parent with its own intro line.
// `model` tells main.js which GLB to load (several stories share one).

import { tale, intro } from "./subcomponents2.js";
import { SUBCOMPONENTS2 } from "./subcomponents2.js";
import { DEEP } from "./deep.js";

const FIRST = { "cpu/substrate": "Sustrato", "cpu/dies": "Chiplet", "ram/chip": "Chip DRAM", "ssd/nand": "Chip NAND",
  "psu/transformer": "Transformador", "cooler/heatpipe": "Heatpipe" };
const pname = (p) => FIRST[p] ?? SUBCOMPONENTS2[p].name;

// common fields: where it hangs from and which GLB it uses
const at = (parent, parts, model, extra = {}) => ({ kicker: "al microscopio", parent, parentName: pname(parent), parts, model, ...extra });

const sram = (parent, parts, where) => tale({ ...at(parent, parts, "deep_sram"), name: "Celdas SRAM", view: [0.55, 0.85, 0.8],
  intro: ["Celdas SRAM", `${where} Cada bit lo guardan 6 transistores: no necesita refresco, pero ocupa mucho más que un bit de DRAM.`, "6 transistores por bit · ×1.000.000"],
  order: ["wordlines", "bitlines", "contacts", "gates", "fins"],
  steps: [
    ["Palabra", "Líneas de palabra", "Al activar una, se abren los dos transistores de acceso de cada celda de esa fila."],
    ["Bits", "Líneas de bit", "Cada celda tiene dos, BL y su contraria. Leer es comparar cuál de las dos baja primero: muy rápido."],
    ["Contactos", "Contactos", "Unen el metal con los transistores de abajo."],
    ["Puertas", "Las puertas", "Cuatro transistores forman dos inversores cruzados: cada uno mantiene al otro, y así el bit se sostiene solo mientras haya corriente. Los otros dos son las puertas de acceso."],
    ["Aletas", "Las aletas de silicio", "El canal de cada transistor: finas aletas verticales (FinFET) que la puerta abraza por tres lados."],
  ],
  end: ["Despiece", "Toda la celda", "Rápida y estable, pero grande: por eso la SRAM se usa en cachés de MB y la DRAM en memorias de GB."],
});

const wiring = (parent, parts) => tale({ ...at(parent, parts, "deep_wiring"), name: "Cableado", view: [0.6, 0.6, 0.9],
  intro: ["El cableado de cobre", "Encima de los transistores hay un rascacielos de pistas de cobre. Aquí, sus tres primeros pisos.", "Doble damasquinado · ×500.000"],
  order: ["dielectric", "m3", "m2", "m1"],
  steps: [
    ["Aislante", "El aislante low-k", "Un vidrio poroso que separa las pistas. Cuanto peor conduce el «ruido» eléctrico entre pistas vecinas, más rápido puede ir el chip."],
    ["Metal 3", "Pistas gruesas", "Los pisos altos llevan pistas más anchas: recorridos largos y alimentación."],
    ["Metal 2", "Pistas cruzadas", "Cada piso va perpendicular al anterior. Las vías (los pilares) bajan de un piso a otro."],
    ["Metal 1", "Pistas finas y barrera", "Las más finas, de unas decenas de nanómetros. Debajo de cada una hay una capa barrera (gris) que impide que el cobre se difunda en el silicio y lo estropee."],
    ["Transistores", "Los transistores", "Abajo del todo, las puertas de los transistores a los que llega todo este cableado.", { same: true, focus: ["devices"] }],
  ],
  end: ["Despiece", "Tres pisos de cableado", "Un chip moderno tiene más de 15 pisos así: kilómetros de cobre en un centímetro cuadrado."],
});

const bump = (parent, parts, where) => tale({ ...at(parent, parts, "deep_bump"), name: "Bump", view: [0.55, 0.5, 1],
  intro: ["Una soldadura microscópica", `${where} Cada bump es una columna de cobre con un capuchón de soldadura: miles de ellas unen el chip con lo que tiene debajo.`, "Ø ~50 µm · ×500"],
  order: ["die", "pillar", "nickel", "solder", "imc"],
  steps: [
    ["Chip", "El chip", "Boca abajo. Su almohadilla de aluminio lleva una capa de anclaje para que el cobre se pegue."],
    ["Pilar", "El pilar de cobre", "Separa el chip del sustrato y conduce bien el calor y la corriente. Al ser una columna, se pueden poner más juntos que con bolas de soldadura."],
    ["Níquel", "La barrera de níquel", "Evita que el estaño de la soldadura se «coma» el cobre con los años."],
    ["Soldadura", "La soldadura", "Estaño con un poco de plata: se funde a ~220 °C y une el pilar con el sustrato."],
    ["Intermetálico", "La capa intermetálica", "Donde estaño y cobre se mezclan nace un compuesto nuevo, fino y duro. Es la verdadera unión… y el punto que se agrieta si se calienta y enfría demasiadas veces."],
  ],
  end: ["Despiece", "Todo el bump", "Chip → pilar → níquel → soldadura → sustrato. Lleva corriente, señales y calor a la vez."],
});

const mlcc = (parent, parts) => tale({ ...at(parent, parts, "deep_mlcc"), name: "Condensador MLCC", view: [0.6, 0.6, 0.9],
  intro: ["Un condensador cerámico", "Del tamaño de un grano de arena. Dentro hay cientos de láminas de metal intercaladas con cerámica.", "MLCC · 0402 · ×100"],
  order: ["term_left", "ceramic", "electrodes_b"],
  steps: [
    ["Terminales", "Los terminales", "Cobre, níquel y estaño: lo que se suelda a la placa. Cada uno conecta con la mitad de las láminas.", { explode: { term_left: 1, term_right: 1 }, focus: ["term_left", "term_right"] }],
    ["Cerámica", "La cerámica", "Titanato de bario: un aislante que se polariza mucho y permite guardar mucha carga en muy poco espacio.", { explode: { term_left: 1, term_right: 1, ceramic: 1 } }],
    ["Electrodos", "Los electrodos", "Láminas de níquel alternas: una va al terminal izquierdo, la siguiente al derecho. Cada pareja es un condensador diminuto, y todos suman.", { explode: { "*": 1 }, focus: ["electrodes_a", "electrodes_b"] }],
  ],
  end: ["Despiece", "Todo el condensador", "Cientos de condensadores en paralelo dentro de una pieza de 1 mm: la reserva de energía más cercana al chip."],
});

const wirebond = (parent, parts, where) => tale({ ...at(parent, parts, "deep_wirebond"), name: "Hilo soldado", view: [0.3, 0.45, 1],
  intro: ["Una soldadura de hilo", `${where} El hilo de oro tiene dos extremos muy distintos: una bola sobre el chip y una «puntada» sobre el sustrato.`, "Ø 25 µm · ×300"],
  order: ["wire", "imc"],
  steps: [
    ["Hilo", "Bola, bucle y puntada", "Una chispa funde la punta del hilo en una bola, que se aplasta sobre el chip con ultrasonidos. Luego el hilo dibuja un arco y se aplasta de lado sobre el sustrato."],
    ["Unión", "La unión intermetálica", "Oro y aluminio se mezclan en la zona de contacto: así queda soldado sin estaño ni pegamento."],
    ["Almohadilla", "La almohadilla del chip", "Un cuadrado de aluminio de unas decenas de micras en el borde del chip.", { same: true, focus: ["die"] }],
  ],
  end: ["Despiece", "Todo el hilo", "Una máquina hace más de 20 de estos por segundo."],
});

const ball = (parent, parts, where) => tale({ ...at(parent, parts, "deep_ball"), name: "Bola de soldadura", view: [0.55, 0.45, 1],
  intro: ["Una bola de soldadura", `${where} Cada bola une una almohadilla del encapsulado con otra de la placa.`, "SAC305 · Ø ~0,3 mm · ×50"],
  order: ["package", "imc_top", "ball", "imc_bottom"],
  steps: [
    ["Encapsulado", "El encapsulado", "Su almohadilla de cobre recibe la bola por arriba."],
    ["Intermetálico", "La capa de arriba", "Una película donde estaño y cobre se han mezclado: la unión real."],
    ["Bola", "La bola", "Estaño, plata y cobre (SAC). En el horno se funde y la tensión superficial la centra sola sobre su almohadilla."],
    ["Abajo", "La capa de abajo", "La misma unión con la placa. Si la placa se dobla o se calienta mucho, aquí es donde se rompe."],
  ],
  end: ["Despiece", "Toda la bola", "Encapsulado → bola → placa: una conexión eléctrica y mecánica a la vez."],
});

const plating = (parent, parts, where) => tale({ ...at(parent, parts, "deep_plating"), name: "Chapado", view: [0.55, 0.6, 0.9],
  intro: ["El chapado de un contacto", `${where} Por fuera es dorado, pero el oro es solo una piel de una micra sobre otros metales.`, "Cobre + níquel + oro · ×5.000"],
  order: ["gold", "nickel"],
  steps: [
    ["Oro", "La capa de oro", "No se oxida nunca, así que el contacto sigue conduciendo tras años y miles de conexiones. Las pequeñas lomas son los únicos puntos que se tocan de verdad.", { explode: { gold: 1, peaks: 1 }, focus: ["gold", "peaks"] }],
    ["Níquel", "La capa de níquel", "Duro, para que el oro no se desgaste, y barrera para que el cobre no migre hacia la superficie.", { explode: { gold: 1, peaks: 1, nickel: 1 } }],
    ["Base", "La base", "Una aleación de cobre que hace de muelle: aprieta el contacto contra su pareja.", { same: true, focus: ["base"] }],
  ],
  end: ["Despiece", "Todo el chapado", "Muelle de cobre + níquel duro + oro inoxidable."],
});

const domains = (parent, parts, where, magnet = false) => tale({ ...at(parent, parts, "deep_domains"), name: magnet ? "Dominios" : "Ferrita", view: [0.5, 0.85, 0.8],
  intro: [magnet ? "Los dominios del imán" : "La ferrita al microscopio", `${where} El material está hecho de granos, y cada grano tiene sus propios pequeños imanes: los dominios.`, "Granos de ~10 µm · ×1.000"],
  order: ["field", "arrows"],
  steps: [
    ["Campo", magnet ? "Magnetizado de fábrica" : "El campo de la bobina", magnet
      ? "Al fabricar el imán se le aplicó un campo enorme que dejó los dominios alineados para siempre: por eso atrae sin corriente."
      : "Cuando pasa corriente por la bobina, el campo (flechas naranjas) intenta alinear todos los dominios. Cuando la corriente cambia de sentido, tienen que girar."],
    ["Dominios", "Los dominios", magnet
      ? "En un imán bien hecho casi todos apuntan igual. Calentarlo demasiado los desordena y el imán se debilita."
      : "Cada flecha es una región con todos sus átomos magnéticos alineados. La ferrita los gira con muy poca energía, por eso sirve a cientos de miles de ciclos por segundo."],
    ["Granos", "Los granos", "Óxido de hierro con níquel o manganeso, prensado y cocido como una cerámica. Al no conducir la electricidad, no se calienta con corrientes parásitas.", { same: true, focus: ["grains"] }],
  ],
  end: ["Despiece", magnet ? "Todo el imán" : "Toda la ferrita", "Millones de imanes diminutos que trabajan juntos."],
});

const trench = (parent, parts, where) => tale({ ...at(parent, parts, "deep_trench"), name: "MOSFET de potencia", view: [0.45, 0.55, 1],
  intro: ["Un MOSFET de potencia", `${where} No es un transistor: son miles de celdas iguales en paralelo, con las puertas enterradas en zanjas.`, "MOSFET de trinchera · ×20.000"],
  order: ["source", "gates", "body", "drain"],
  steps: [
    ["Fuente", "El metal de fuente", "Cubre toda la cara de arriba: por aquí sale la corriente de todas las celdas a la vez."],
    ["Puertas", "Puertas en trinchera", "Zanjas excavadas en el silicio, forradas de óxido y rellenas de polisilicio. Con tensión en la puerta se forma un canal en sus paredes y la corriente baja en vertical."],
    ["Cuerpo", "Cuerpo P y fuentes N+", "Sin tensión en la puerta, la capa P bloquea el paso. Las franjas N+ son la entrada de electrones de cada celda."],
    ["Drenador", "El drenador", "La cara de abajo entera, soldada al encapsulado: por ahí entra la corriente y sale el calor.", { view: [0.45, -0.5, 1] }],
    ["Deriva", "La zona de deriva", "Silicio poco dopado que aguanta la tensión cuando el MOSFET está apagado. Más gruesa = aguanta más voltios, pero conduce peor.", { same: true, focus: ["drift"] }],
  ],
  end: ["Despiece", "Toda la celda", "Corriente vertical, puertas enterradas, miles de celdas en paralelo: así se conmutan decenas de amperios."],
});

const led = (parent, parts) => tale({ ...at(parent, parts, "deep_led"), name: "Chip LED", view: [0.55, 0.6, 0.9],
  intro: ["Un chip LED", "Cada emisor de color es un chip de nitruro de galio de un cuarto de milímetro. La luz nace en unas capas de pocos nanómetros.", "InGaN · ×1.000"],
  order: ["photons", "pads", "ito", "pgan", "mqw"],
  steps: [
    ["Luz", "La luz", "Sale por arriba. El color depende de cuánto indio lleven los pozos cuánticos: más indio, más rojo; menos, más azul."],
    ["Contactos", "Los contactos", "Dos almohadillas de oro: una sobre la capa P y otra sobre la N, que queda al aire en un escalón."],
    ["ITO", "El contacto transparente", "Óxido de indio y estaño: conduce la corriente y a la vez deja salir la luz."],
    ["P", "GaN tipo P", "Le faltan electrones: aporta «huecos»."],
    ["Pozos", "Los pozos cuánticos", "Capas alternas de pocos nanómetros. Aquí cada electrón se encuentra con un hueco y la energía sobrante sale como un fotón."],
    ["N y zafiro", "GaN tipo N y zafiro", "La capa N aporta electrones. Todo crece encima de un cristal de zafiro.", { same: true, focus: ["ngan", "sapphire"] }],
  ],
  end: ["Despiece", "Todo el chip", "Electrón + hueco = luz. Sin filamento, sin calor apenas."],
});

const foil = (parent, parts, where) => tale({ ...at(parent, parts, "deep_foil"), name: "Láminas", view: [0.55, 0.6, 0.9],
  intro: ["Las láminas por dentro", `${where} El secreto de su capacidad está en la superficie del ánodo: grabada con millones de túneles.`, "×2.000"],
  order: ["cathode", "paper", "oxide"],
  steps: [
    ["Cátodo", "La lámina de cátodo", "Aluminio sin tratar. Conecta con el electrolito, que es el verdadero segundo electrodo."],
    ["Papel", "Papel con electrolito", "Papel empapado en un líquido conductor que se mete hasta el fondo de cada túnel del ánodo."],
    ["Óxido", "El óxido de aluminio", "Una capa finísima que recubre el ánodo, también por dentro de los túneles (por eso cuelga en columnas). Es el aislante del condensador: más fina = más capacidad, pero aguanta menos voltios."],
    ["Ánodo", "El ánodo grabado", "Los puntos oscuros son bocas de túneles grabados con ácido: multiplican la superficie por 50 o 100.", { same: true, focus: ["anode"] }],
  ],
  end: ["Despiece", "Todas las capas", "Ánodo · óxido · electrolito · cátodo, enrollado muchas veces."],
});

const reuse = (base, parent, parts, name, introArgs, extra = {}) => ({
  ...base, ...at(parent, parts, extra.model), name, ...extra,
  steps: [{ ...base.steps[0], title: name, html: intro(pname(parent), ...introArgs, "al microscopio") }, ...base.steps.slice(1)],
});
const T = DEEP["cpu/dies/transistor"], C = DEEP["ram/chip/cell"], W = DEEP["cooler/heatpipe/wick"];

export const DEEP2 = {
  // CPU
  "cpu/dies/sram": sram("cpu/dies", ["l3"], "La caché L3 son 32 MB de esto."),
  "cpu/dies/wiring": wiring("cpu/dies", ["metal_low", "metal_mid", "metal_top"]),
  "cpu/dies/bump": bump("cpu/dies", ["bumps"], "Las conexiones del chiplet."),
  "cpu/substrate/bump": bump("cpu/substrate", ["top"], "Los bumps C4 del sustrato."),
  "cpu/substrate/mlcc": mlcc("cpu/substrate", ["caps"]),
  "cpu/substrate/plating": plating("cpu/substrate", ["lga"], "Una almohadilla LGA."),
  "cpu/ihs/plating": plating("cpu/ihs", ["gold"], "La zona dorada de la tapa, donde se suelda el indio."),
  // RAM
  "ram/chip/wire": wirebond("ram/chip", ["wires"], "Uno de los hilos del chip DRAM."),
  "ram/chip/ball": ball("ram/chip", ["balls"], "Una de las 78 bolas del chip DRAM."),
  "ram/pmic/wire": wirebond("ram/pmic", ["wires"], "Uno de los hilos del PMIC."),
  "ram/pmic/trench": trench("ram/pmic", ["die"], "Los interruptores del regulador del módulo."),
  "ram/light/led": led("ram/light", ["dies"]),
  // GPU
  "gpu/chip/bump": bump("gpu/chip", ["bumps"], "Las conexiones del chip gráfico."),
  "gpu/chip/mlcc": mlcc("gpu/chip", ["caps"]),
  "gpu/chip/ball": ball("gpu/chip", ["balls"], "Una de las bolas bajo el chip gráfico."),
  "gpu/vram/cell": reuse(C, "gpu/vram", ["pattern"], "Celdas GDDR", ["Las celdas GDDR", "Por dentro, la memoria gráfica es DRAM: un transistor y un condensador por bit, igual que la RAM.", "1T1C · ×100.000"], { model: "sub_ram_chip_cell" }),
  "gpu/vram/wire": wirebond("gpu/vram", ["wires"], "Uno de los hilos del chip GDDR."),
  "gpu/vram/ball": ball("gpu/vram", ["balls"], "Una de las bolas del chip GDDR."),
  "gpu/vrm/ferrite": domains("gpu/vrm", ["core_top", "core_bottom"], "El núcleo de la bobina de la fase."),
  "gpu/vrm/mosfet": trench("gpu/vrm", ["mos_dies"], "El MOSFET grande del power stage."),
  "gpu/heatsink/wick": reuse(W, "gpu/heatsink", ["wick_top", "wick_bottom"], "Mecha", ["La mecha de la cámara", "Igual que en un heatpipe: granos de cobre sinterizados que devuelven el agua al centro caliente.", "×200"], { model: "sub_cooler_heatpipe_wick" }),
  "gpu/port/plating": plating("gpu/port", ["contacts"], "Uno de los 20 contactos del puerto."),
  // motherboard
  "motherboard/socket/plating": plating("motherboard/socket", ["contacts"], "La punta de un pin del zócalo."),
  "motherboard/socket/ball": ball("motherboard/socket", ["balls"], "Una de las bolas bajo el zócalo."),
  "motherboard/vrm/ferrite": domains("motherboard/vrm", ["core_top", "core_bottom"], "El núcleo de la bobina de la fase."),
  "motherboard/vrm/mosfet": trench("motherboard/vrm", ["mos_dies"], "El MOSFET grande del power stage."),
  "motherboard/chipset/transistor": reuse(T, "motherboard/chipset", ["blocks"], "Transistor", ["Un transistor del chipset", "El chipset se fabrica con un proceso algo más antiguo que la CPU, pero la idea es la misma: interruptores controlados por tensión.", "×1.000.000"], { model: "sub_cpu_dies_transistor", match: ["substrate"] }),
  "motherboard/chipset/bump": bump("motherboard/chipset", ["bumps"], "Las conexiones del chipset."),
  "motherboard/chipset/mlcc": mlcc("motherboard/chipset", ["caps"]),
  "motherboard/chipset/ball": ball("motherboard/chipset", ["balls"], "Una de las bolas del chipset."),
  "motherboard/pcie/plating": plating("motherboard/pcie", ["contacts"], "La punta de un contacto de la ranura."),
  "motherboard/dimm/plating": plating("motherboard/dimm", ["contacts"], "La punta de un contacto de la ranura."),
  "motherboard/bios/cell": tale({ ...at("motherboard/bios", ["die"], "deep_floating"), name: "Celda flash", view: [0.55, 0.6, 0.9],
    intro: ["Una celda de puerta flotante", "La BIOS guarda el firmware en celdas flash clásicas: un transistor con una puerta extra, aislada por todos lados, que atrapa electrones.", "Puerta flotante · ×1.000.000"],
    order: ["control", "ono", "floating", "tunnel"],
    steps: [
      ["Control", "La puerta de control", "La que se activa para leer o escribir."],
      ["Aislante", "El aislante entre puertas", "Rodea la puerta flotante por arriba: los electrones atrapados no tienen por dónde salir."],
      ["Flotante", "La puerta flotante", "Sin ningún cable: los electrones (en azul) quedan atrapados aquí durante más de 10 años. Si hay electrones, el transistor cuesta más de encender: eso es un 0."],
      ["Túnel", "El óxido de túnel", "Con una tensión alta, los electrones lo cruzan por efecto túnel para escribir o borrar."],
      ["Canal", "Fuente, drenador y canal", "El transistor de abajo: leer es comprobar si conduce.", { same: true, focus: ["substrate"] }],
    ],
    end: ["Despiece", "Toda la celda", "El antepasado directo de las celdas 3D de tu SSD."] }),
  "motherboard/bios/wire": wirebond("motherboard/bios", ["wires"], "Uno de los hilos del chip BIOS."),
  "motherboard/cmos/chem": tale({ ...at("motherboard/cmos", ["anode", "separator", "cathode"], "deep_battery"), name: "Química", view: [0.55, 0.6, 0.9],
    intro: ["La química de la pila", "Por qué da 3 V: el litio quiere soltar un electrón y el dióxido de manganeso quiere recibirlo.", "Li / MnO₂ · ×10.000.000"],
    order: ["electrons", "anode", "ions", "separator"],
    steps: [
      ["Electrones", "Los electrones van por fuera", "Del litio salen electrones que recorren el circuito (el reloj de la placa) antes de llegar al otro lado. Eso es la corriente."],
      ["Litio", "El ánodo de litio", "Metal muy reactivo: cada átomo cede un electrón y se convierte en un ion Li⁺."],
      ["Iones", "Los iones de litio", "Viajan por dentro de la pila, a través del electrolito, hacia el cátodo."],
      ["Separador", "El separador", "Una membrana porosa: deja pasar iones pero no electrones. Si los dejara pasar, la pila se descargaría sola."],
      ["Cátodo", "El cristal de MnO₂", "Los iones se meten entre los huecos del cristal (en gris claro) y recogen los electrones que vuelven del circuito.", { same: true, focus: ["cathode"] }],
    ],
    end: ["Despiece", "Toda la reacción", "Electrones por fuera, iones por dentro: hasta que se acaba el litio."] }),
  // fan
  "fan/stator/lamination": tale({ ...at("fan/stator", ["laminations"], "deep_lamination"), name: "Chapas", view: [0.55, 0.55, 0.9],
    intro: ["Por qué chapas y no un bloque", "El campo de las bobinas cambia sin parar e induce corrientes dentro del propio acero, que solo producen calor.", "Acero al silicio · ×50"],
    order: ["eddies", "coating"],
    steps: [
      ["Corrientes", "Corrientes parásitas", "Remolinos de corriente dentro del metal. En un bloque macizo serían enormes; en cada chapa fina quedan pequeñitos."],
      ["Barniz", "El barniz aislante", "Separa cada chapa de la siguiente para que las corrientes no puedan pasar de una a otra."],
      ["Chapas", "Las chapas", "Acero con un poco de silicio, que conduce peor la electricidad pero igual de bien el magnetismo: justo lo que hace falta.", { same: true, focus: ["sheets"] }],
    ],
    end: ["Despiece", "Todo el núcleo", "Mismo magnetismo, mucho menos calor."] }),
  "fan/magnet/domains": domains("fan/magnet", ["poles_n", "poles_s"], "Un trozo de uno de los polos del imán.", true),
  "fan/led/led": led("fan/led", ["dies"]),
  "fan/driver/transistor": reuse(T, "fan/driver", ["die"], "Transistor", ["Un transistor del controlador", "El chip del ventilador usa transistores mucho más grandes y antiguos, pero funcionan igual.", "×1.000.000"], { model: "sub_cpu_dies_transistor", match: ["substrate"] }),
  "fan/driver/wire": wirebond("fan/driver", ["wires"], "Uno de los hilos del chip del motor."),
  // PSU
  "psu/transformer/ferrite": domains("psu/transformer", ["core_top", "core_bottom"], "El núcleo del transformador."),
  "psu/emi/ferrite": domains("psu/emi", ["core"], "El anillo de la bobina EMI."),
  "psu/pfcchoke/ferrite": domains("psu/pfcchoke", ["core"], "El núcleo de la bobina PFC (polvo de hierro: granos aislados entre sí)."),
  "psu/bulkcap/foil": foil("psu/bulkcap", ["roll"], "El condensador grande: láminas para 420 V."),
  "psu/outcap/foil": foil("psu/outcap", ["roll"], "El condensador de salida: óxido más fino, más capacidad."),
  "psu/mosfet/trench": trench("psu/mosfet", ["die"], "El chip del MOSFET de 650 V."),
  "psu/bridge/diode": tale({ ...at("psu/bridge", ["die"], "deep_diode"), name: "Diodo", view: [0.55, 0.55, 0.9],
    intro: ["Un diodo por dentro", "Dos tipos de silicio pegados: uno con electrones de sobra y otro con «huecos» de sobra.", "Unión PN · ×10.000"],
    order: ["anode", "p_layer", "depletion"],
    steps: [
      ["Ánodo", "El contacto de ánodo", "Por aquí entra la corriente cuando el diodo conduce."],
      ["P", "Silicio tipo P", "Le faltan electrones: está lleno de huecos (blanco) que se comportan como cargas positivas."],
      ["Unión", "La zona de unión", "Donde se tocan, electrones y huecos se anulan y dejan una zona sin cargas libres. Polarizada en un sentido se estrecha y deja pasar la corriente; en el otro se ensancha y la bloquea."],
      ["N", "Silicio tipo N", "Electrones de sobra (azul), listos para cruzar la unión.", { same: true, focus: ["n_layer"] }],
    ],
    end: ["Despiece", "Todo el diodo", "Una válvula de un solo sentido hecha de silicio."] }),
  // SSD
  "ssd/nand/wire": wirebond("ssd/nand", ["wires"], "Uno de los hilos de la pila de chips NAND."),
  "ssd/nand/ball": ball("ssd/nand", ["balls"], "Una de las bolas del chip NAND."),
  "ssd/controller/transistor": reuse(T, "ssd/controller", ["blocks"], "Transistor", ["Un transistor del controlador", "Millones de estos ejecutan el firmware del SSD y corrigen errores.", "×1.000.000"], { model: "sub_cpu_dies_transistor", match: ["substrate"] }),
  "ssd/controller/bump": bump("ssd/controller", ["bumps"], "Las conexiones del controlador."),
  "ssd/controller/ball": ball("ssd/controller", ["balls"], "Una de las bolas del controlador."),
  "ssd/dram/cell": reuse(C, "ssd/dram", ["pattern"], "Celdas DRAM", ["Las celdas de la caché", "La misma DRAM que tu RAM: un condensador y un transistor por bit.", "1T1C · ×100.000"], { model: "sub_ram_chip_cell" }),
  "ssd/dram/wire": wirebond("ssd/dram", ["wires"], "Uno de los hilos de la caché."),
  "ssd/dram/ball": ball("ssd/dram", ["balls"], "Una de las bolas de la caché."),
  // cooler
  "cooler/coldplate/wick": reuse(W, "cooler/coldplate", ["pipes"], "Mecha", ["Dentro del tubo aplastado", "En la base es donde el agua hierve: la mecha la mantiene empapada.", "×200"], { model: "sub_cooler_heatpipe_wick" }),
};
