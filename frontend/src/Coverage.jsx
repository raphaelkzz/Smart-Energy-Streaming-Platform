import React from 'react';

export function Coverage({ days }) {
  return <section className="panel"><div className="panel-title"><div>
    <h2>Mức độ đầy đủ của số đo</h2>
    <p>Mỗi kỳ dài 15 phút. Số đo bằng 0 vẫn được tính là đã nhận.</p>
  </div></div>
    <ul className="coverage-list">{days.map(day => <li key={day.day}>
      <strong>{day.day.split('-').reverse().join('/')}</strong>{' · '}
      {day.status === 'dst' ? 'Ngày đổi giờ, bỏ qua đánh giá.' :
        day.status === 'outside_replay' ? 'Ngoài phạm vi của lượt phát này.' : <>
          Đã nhận {day.received}/{day.expected} kỳ đo.
          {!!day.missing.length && <details><summary>Thiếu {day.missing.length} kỳ · Tổng điện năng chưa đầy đủ</summary><p>{day.missing.join(', ')}</p></details>}
          {!!day.pending.length && <details><summary>Đang chờ {day.pending.length} kỳ</summary><p>{day.pending.join(', ')}</p></details>}
        </>}
    </li>)}</ul>
  </section>;
}
