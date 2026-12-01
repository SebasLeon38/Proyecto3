db.resenas.aggregate([
  {
    $match: {
      estado: { $in: ["publicada", "destacada"] },
      fecha_creacion: {
        $gte: new Date("2026-01-01"),
        $lt: new Date("2027-01-01")
      }
    }
  },
  {
    $group: {
      _id: "$conductor.documento_identidad",
      conductor: { $first: "$conductor.nombre" },
      zona: { $first: "$conductor.zona_tarifaria_origen" },
      promedio: { $avg: "$calificacion" },
      total_resenas: { $sum: 1 }
    }
  },
  { $sort: { promedio: -1, total_resenas: -1 } },
  { $limit: 10 },
  {
    $project: {
      _id: 0,
      conductor: 1,
      zona: 1,
      promedio: { $round: ["$promedio", 2] },
      total_resenas: 1
    }
  }
])
