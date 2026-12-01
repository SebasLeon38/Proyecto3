const conductores = [
  { documento_identidad: "1001", nombre: "Carlos Ruiz", universidad: "Uniandes", zona_tarifaria_origen: "Norte" },
  { documento_identidad: "1002", nombre: "Laura Gómez", universidad: "Javeriana", zona_tarifaria_origen: "Sur" },
  { documento_identidad: "1003", nombre: "Mateo Silva", universidad: "Javeriana", zona_tarifaria_origen: "Norte" },
  { documento_identidad: "1004", nombre: "Daniela Rojas", universidad: "Uniandes", zona_tarifaria_origen: "Centro" },
  { documento_identidad: "1005", nombre: "Andrés Vargas", universidad: "Nacional", zona_tarifaria_origen: "Sur" },
  { documento_identidad: "1006", nombre: "Camila Torres", universidad: "Nacional", zona_tarifaria_origen: "Centro" },
  { documento_identidad: "1007", nombre: "Julián Castro", universidad: "Uniandes", zona_tarifaria_origen: "Norte" },
  { documento_identidad: "1008", nombre: "Valentina Ortiz", universidad: "Javeriana", zona_tarifaria_origen: "Centro" },
  { documento_identidad: "1009", nombre: "Sebastián Peña", universidad: "Nacional", zona_tarifaria_origen: "Norte" },
  { documento_identidad: "1010", nombre: "Mariana Cruz", universidad: "Uniandes", zona_tarifaria_origen: "Sur" },
  { documento_identidad: "1011", nombre: "Felipe Herrera", universidad: "Javeriana", zona_tarifaria_origen: "Sur" },
  { documento_identidad: "1012", nombre: "Natalia Mejía", universidad: "Nacional", zona_tarifaria_origen: "Norte" }
];
const pasajeros = [
  { documento_identidad: "2001", nombre: "Ana Pérez" },
  { documento_identidad: "2002", nombre: "Luis Mora" },
  { documento_identidad: "2003", nombre: "Sara Díaz" },
  { documento_identidad: "2004", nombre: "Pablo Gil" },
  { documento_identidad: "2005", nombre: "Isabela León" },
  { documento_identidad: "2006", nombre: "Tomás Ríos" },
  { documento_identidad: "2007", nombre: "Juliana Prieto" },
  { documento_identidad: "2008", nombre: "Nicolás Duarte" },
  { documento_identidad: "2009", nombre: "Paula Medina" },
  { documento_identidad: "2010", nombre: "Santiago Ávila" },
  { documento_identidad: "2011", nombre: "Lucía Navarro" },
  { documento_identidad: "2012", nombre: "Diego Salazar" },
  { documento_identidad: "2013", nombre: "María Quintero" },
  { documento_identidad: "2014", nombre: "Esteban Cárdenas" },
  { documento_identidad: "2015", nombre: "Laura Beltrán" }
];
const baseCalif = [5, 4, 4, 3, 5, 2, 4, 3, 5, 3, 4, 2];
const comentarios = { 1: "Muy mala experiencia", 2: "No me gustó el viaje", 3: "Viaje regular", 4: "Buen viaje en general", 5: "Excelente servicio" };
const docs = [];
const califs = [];
for (let i = 0; i < 120; i++) {
  const c = i % 12;
  const j = Math.floor(i / 12);
  const calif = Math.min(5, Math.max(1, baseCalif[c] + (j % 3) - 1));
  const fecha = new Date(Date.UTC(2026, j % 11, 1 + (i % 28), 14, 0, 0));
  const idViaje = 101 + i;
  const pas = pasajeros[(i * 7 + 3) % 15];
  const estado = i % 17 === 0 ? "eliminada" : (i % 13 === 0 ? "destacada" : "publicada");
  const doc = {
    id_viaje: NumberInt(idViaje),
    id_reserva: NumberInt(idViaje),
    pasajero: pas,
    conductor: conductores[c],
    calificacion: NumberInt(calif),
    comentario: comentarios[calif],
    estado: estado,
    utilidad: NumberInt(i % 8),
    fecha_creacion: fecha
  };
  if (estado === "eliminada") {
    doc.fecha_eliminacion = new Date(fecha.getTime() + 2 * 86400000);
  } else if (i % 3 === 0) {
    doc.respuesta = { texto: "Gracias por tu comentario", fecha_respuesta: new Date(fecha.getTime() + 86400000) };
  }
  docs.push(doc);
  if (i % 5 !== 4) {
    califs.push({
      id_viaje: NumberInt(idViaje),
      id_reserva: NumberInt(idViaje),
      id_conductor: conductores[c].documento_identidad,
      id_pasajero: pas.documento_identidad,
      calificacion: NumberInt(((i * 3) % 5) + 1),
      comentario: i % 3 === 0 ? null : "Pasajero puntual",
      fecha_creacion: new Date(fecha.getTime() + 3600000)
    });
  }
}
db.resenas.insertMany(docs);
db.calificaciones_pasajeros.insertMany(califs);
