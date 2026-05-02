import "./ROIPanel.css";

function LiveDetection({ detection }) {
  if (!detection) {
    return (
      <div className="roi-panel__live">
        <div className="roi-panel__live-label">Live Detection</div>
        <div className="roi-panel__no-face">— awaiting stream —</div>
      </div>
    );
  }

  if (!detection.face_detected) {
    return (
      <div className="roi-panel__live">
        <div className="roi-panel__live-label">Live Detection</div>
        <div className="roi-panel__no-face">no face detected</div>
      </div>
    );
  }

  const { bounding_box: bb, confidence } = detection;

  return (
    <div className="roi-panel__live">
      <div className="roi-panel__live-label">Live Detection</div>

      <div className="roi-panel__bbox">
        <div className="roi-panel__bbox-item">
          <span className="roi-panel__bbox-key">X</span>
          <span className="roi-panel__bbox-val">{bb.x}</span>
        </div>
        <div className="roi-panel__bbox-item">
          <span className="roi-panel__bbox-key">Y</span>
          <span className="roi-panel__bbox-val">{bb.y}</span>
        </div>
        <div className="roi-panel__bbox-item roi-panel__bbox-item--highlight">
          <span className="roi-panel__bbox-key">W</span>
          <span className="roi-panel__bbox-val">{bb.width}</span>
        </div>
        <div className="roi-panel__bbox-item roi-panel__bbox-item--highlight">
          <span className="roi-panel__bbox-key">H</span>
          <span className="roi-panel__bbox-val">{bb.height}</span>
        </div>
      </div>

      {confidence != null && (
        <div className="roi-panel__confidence">
          <span className="roi-panel__confidence-label">Conf</span>
          <div className="roi-panel__confidence-bar">
            <div
              className="roi-panel__confidence-fill"
              style={{ width: `${(confidence * 100).toFixed(0)}%` }}
            />
          </div>
          <span className="roi-panel__confidence-val">
            {(confidence * 100).toFixed(0)}%
          </span>
        </div>
      )}
    </div>
  );
}

function RecordRow({ record, index }) {
  const { bounding_box: bb, confidence, detected_at } = record;
  const time = new Date(detected_at).toLocaleTimeString("en-US", {
    hour12: false,
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  return (
    <div className="roi-panel__record">
      <span className="roi-panel__record-index">{index + 1}</span>
      <span className="roi-panel__record-coords">
        <span>{bb.x},{bb.y}</span> {bb.width}×{bb.height}
      </span>
      <span className="roi-panel__record-conf">
        {(confidence * 100).toFixed(0)}%
      </span>
      <span className="roi-panel__record-time">{time}</span>
    </div>
  );
}

export function ROIPanel({ detection, records, total, page, loading, error, goToPage }) {
  const pageSize = 50;
  const totalPages = Math.ceil(total / pageSize);

  return (
    <aside className="roi-panel">
      <div className="roi-panel__header">
        <span className="roi-panel__title">ROI Data</span>
        <span className="roi-panel__count">
          <span>{total}</span> records
        </span>
      </div>

      <LiveDetection detection={detection} />

      <div className="roi-panel__records">
        <div className="roi-panel__records-label">Session History</div>

        {loading && (
          <div className="roi-panel__loading">FETCHING...</div>
        )}

        {error && (
          <div className="roi-panel__error">ERR: {error}</div>
        )}

        {!loading && !error && records.length === 0 && (
          <div className="roi-panel__empty">no records yet</div>
        )}

        {records.map((record, i) => (
          <RecordRow
            key={record.id}
            record={record}
            index={(page - 1) * pageSize + i}
          />
        ))}
      </div>

      {totalPages > 1 && (
        <div className="roi-panel__pagination">
          <span className="roi-panel__page-info">
            <span>{page}</span> / {totalPages}
          </span>
          <div className="roi-panel__page-btns">
            <button
              className="roi-panel__page-btn"
              onClick={() => goToPage(page - 1)}
              disabled={page <= 1}
            >
              PREV
            </button>
            <button
              className="roi-panel__page-btn"
              onClick={() => goToPage(page + 1)}
              disabled={page >= totalPages}
            >
              NEXT
            </button>
          </div>
        </div>
      )}
    </aside>
  );
}