db.resenas.aggregate([
  { $match: { "pasajero.documento_identidad": "2001", estado: { $ne: "eliminada" }, fecha_creacion: { $gte: new Date("2026-01-01"), $lt: new Date("2027-01-01") } } },
  { $group: { _id: "$pasajero.documento_identidad", pasajero: { $first: "$pasajero.nombre" }, total_escritas: { $sum: 1 }, suma: { $sum: "$calificacion" }, con_respuesta: { $sum: { $cond: [{ $eq: [{ $type: "$respuesta" }, "object"] }, 1, 0] } } } },
  { $lookup: { from: "calificaciones_pasajeros", let: { idp: "$_id" }, pipeline: [ { $match: { $expr: { $eq: ["$id_pasajero", "$$idp"] }, fecha_creacion: { $gte: new Date("2026-01-01"), $lt: new Date("2027-01-01") } } }, { $group: { _id: null, suma: { $sum: "$calificacion" }, total: { $sum: 1 } } } ], as: "recibidas" } },
  { $project: { _id: 0, pasajero: 1, total_escritas: 1, promedio_otorgado: { $round: [{ $divide: ["$suma", "$total_escritas"] }, 2] }, con_respuesta: 1, calificaciones_recibidas: { $ifNull: [{ $first: "$recibidas.total" }, 0] }, promedio_recibido: { $round: [{ $divide: [{ $first: "$recibidas.suma" }, { $first: "$recibidas.total" }] }, 2] } } }
])
