db.resenas.aggregate([
  {
    $match: {
      "conductor.documento_identidad": "1001",
      estado: { $in: ["publicada", "destacada"] },
      fecha_creacion: {
        $gte: new Date("2026-01-01"),
        $lt: new Date("2027-01-01")
      }
    }
  },
  {
    $group: {
      _id: { $month: "$fecha_creacion" },
      conductor: { $first: "$conductor.nombre" },
      promedio: { $avg: "$calificacion" },
      total_resenas: { $sum: 1 }
    }
  },
  { $sort: { _id: 1 } },
  {
    $project: {
      _id: 0,
      conductor: 1,
      mes: "$_id",
      promedio: { $round: ["$promedio", 2] },
      total_resenas: 1
    }
  }
])
