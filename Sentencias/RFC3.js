db.resenas.aggregate([
  { $match: { estado: { $in: ["publicada", "destacada"] } } },
  {
    $group: {
      _id: "$conductor.documento_identidad",
      conductor: { $first: "$conductor.nombre" },
      universidad: { $first: "$conductor.universidad" },
      zona: { $first: "$conductor.zona_tarifaria_origen" },
      suma: { $sum: "$calificacion" },
      total_resenas: { $sum: 1 },
      con_respuesta: {
        $sum: { $cond: [{ $eq: [{ $type: "$respuesta" }, "object"] }, 1, 0] }
      }
    }
  },
  {
    $setWindowFields: {
      partitionBy: "$zona",
      output: {
        suma_zona: { $sum: "$suma" },
        total_zona: { $sum: "$total_resenas" }
      }
    }
  },
  { $match: { universidad: "Uniandes" } },
  {
    $project: {
      _id: 0,
      conductor: 1,
      universidad: 1,
      zona: 1,
      promedio: { $round: [{ $divide: ["$suma", "$total_resenas"] }, 2] },
      total_resenas: 1,
      porcentaje_respuesta: {
        $round: [{ $multiply: [{ $divide: ["$con_respuesta", "$total_resenas"] }, 100] }, 2]
      },
      promedio_zonal: { $round: [{ $divide: ["$suma_zona", "$total_zona"] }, 2] },
      por_debajo_zonal: {
        $lt: [
          { $divide: ["$suma", "$total_resenas"] },
          { $divide: ["$suma_zona", "$total_zona"] }
        ]
      }
    }
  },
  { $sort: { promedio: 1 } }
])
