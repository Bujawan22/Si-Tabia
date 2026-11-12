function StepList({ title, items, ordered = false }) {
  if (!items?.length) return null
  const List = ordered ? 'ol' : 'ul'

  return (
    <section className="recommendation-section">
      <h2>{title}</h2>
      <List>
        {items.map((item, index) => (
          <li key={`${title}-${index}`}>
            {typeof item === 'string' ? item : (
              <>
                <strong>{item.tindakan}</strong>
                {item.cara_melakukan && <span> {item.cara_melakukan}</span>}
                {item.tujuan && <span> Tujuan: {item.tujuan}</span>}
                {item.kondisi_penerapan && <span> Kondisi: {item.kondisi_penerapan}</span>}
              </>
            )}
          </li>
        ))}
      </List>
    </section>
  )
}

function RecommendationSection({ recommendation }) {
  if (!recommendation) return null
  const assessment = recommendation.penilaian_foto
  const treatment = recommendation.obat_dan_pengendalian
  const treatmentOptions = treatment?.pilihan || []

  return (
    <>
      <p className="recommendation-intro">{recommendation.ringkasan}</p>
      <div className="recommendation-layout">
        <div className="recommendation-content">
          {assessment && (
            <section className="recommendation-section">
              <h2>Penilaian foto</h2>
              <p>{assessment.penjelasan}</p>
              {assessment.temuan_visual?.length > 0 && (
                <ul>
                  {assessment.temuan_visual.map((finding, index) => <li key={index}>{finding}</li>)}
                </ul>
              )}
            </section>
          )}
          <StepList title="Penanganan pertama" items={recommendation.penanganan_pertama} ordered />
          <StepList title="Perawatan lanjutan" items={recommendation.perawatan_lanjutan} ordered />
          <section className="recommendation-section">
            <h2>Obat dan pengendalian</h2>
            <p>{treatment?.alasan || 'Tidak ada informasi pengendalian tambahan.'}</p>
            {treatmentOptions.map((option, index) => (
              <div key={index}>
                <p><strong>{option.kelompok_pengendalian}</strong> — {option.sasaran}</p>
                {option.contoh_bahan_aktif?.length > 0 && (
                  <p>Contoh bahan aktif: {option.contoh_bahan_aktif.join(', ')}</p>
                )}
                {option.syarat_penggunaan && <p>Syarat: {option.syarat_penggunaan}</p>}
                {option.petunjuk_penggunaan && <p>Petunjuk: {option.petunjuk_penggunaan}</p>}
                {option.perhatian?.length > 0 && <StepList title="Perhatian" items={option.perhatian} />}
              </div>
            ))}
          </section>
          <StepList title="Pencegahan" items={recommendation.pencegahan} />
          <StepList title="Yang perlu dihindari" items={recommendation.yang_harus_dihindari} />
          <StepList title="Kapan perlu bantuan" items={recommendation.tanda_perlu_bantuan} />
        </div>
        <aside className="recommendation-aside">
          <h3>Batas penilaian</h3>
          <p>{recommendation.batas_penilaian}</p>
          <p>Saran ini merupakan informasi awal berdasarkan foto, bukan pengganti pemeriksaan ahli.</p>
        </aside>
      </div>
    </>
  )
}

export default RecommendationSection
