/** Un recinto corresponde a una instancia física, aunque repita protocolo. */
export type DraftRoom = {label: string; page: number; room_code: string | null};
export interface InspectionPlan {
  filename: string;
  sha256: string;
  revision: string;
  confirmed: true;
  protocol_version: string;
  rooms: {label: string; page: number; room_code: string}[];
}

const aliases: [RegExp, string | null][] = [
  [/^(?:bano|bano principal|bano de visitas|bano visitas|bano suite|wc|servicio higienico)$/, "BANO_PRINCIPAL"],
  [/^(?:cocina|cocina integrada|cocina americana|kitchenette)$/, "COCINA"],
  [/^(?:dormitorio|dormitorio principal|dorm|habitacion|dormitorio suite|estar|sala de estar|living|comedor|living comedor|estar comedor)$/, "DORMITORIO_ESTAR"],
  [/^(?:tablero electrico|tablero general|tablero|t d a|tda)$/, "TABLERO_ELECTRICO"],
  [/^(?:logia|terraza|balcon|pasillo|lavadero|lavanderia|hall|hall de acceso|bodega|closet|walk in closet|patio|estudio|oficina|escalera|acceso|vestidor|quincho|estacionamiento)$/, null],
];

/** Reconoce rótulos completos sin inferir recintos a partir de notas o cotas. */
export function detectRooms(lines: {text: string; page: number}[]): DraftRoom[] {
  const rooms: DraftRoom[] = [];
  for (const {text, page} of lines) {
    const label = text.trim();
    const key = label.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
      .replace(/[-./_]+/g, " ").replace(/\s+/g," ").trim()
      .replace(/\s*(?:n[°º]?\s*)?\d{1,3}[a-z]?$/, "").trim();
    const match = aliases.find(([pattern]) => pattern.test(key));
    if (match) rooms.push({label, page, room_code: match[1]});
  }
  return rooms;
}

/** El servidor reconstruye el mismo identificador desde el orden confirmado. */
export function planInstanceId(session: string, index: number, step: string) {
  return session + "__r" + index + "__" + step;
}

type Fragment = {str:string; transform:number[]; width:number; height:number; hasEOL:boolean};

/** Reconstruye palabras sin unir recintos alineados en la misma fila. */
export function groupLabels(items: Fragment[], page: number) {
  const lines: {text:string; page:number}[] = [];
  let line = "", right = 0, y = 0;
  const flush = () => {
    if (line.trim()) lines.push({text:line.trim(), page});
    line = "";
  };
  for (const item of items) {
    // PDF.js representa incluso la distancia entre dos recintos como un espacio.
    if (!item.str.trim()) {
      if (item.hasEOL) flush();
      continue;
    }
    const [, , , , x, baseline] = item.transform;
    const gap = x - right;
    const height = Math.max(1, item.height);
    if (line && (Math.abs(baseline-y) > height * .4 || gap > height || gap < -height)) flush();
    if (line && gap > height * .15) line += " ";
    line += item.str;
    right = x + item.width;
    y = baseline;
    if (item.hasEOL) flush();
  }
  flush();
  return lines;
}
