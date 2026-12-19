export const number = (value, digits = 2) => new Intl.NumberFormat('vi-VN', {
  maximumFractionDigits: digits,
}).format(Number(value));

export function nextDay(day) {
  const date = new Date(day + 'T00:00:00Z');
  date.setUTCDate(date.getUTCDate() + 1);
  return date.toISOString().slice(0, 10);
}

export function dateRange(from, to) {
  if (!/^2014-\d{2}-\d{2}$/.test(from) || !/^2014-\d{2}-\d{2}$/.test(to) ||
      from < '2014-01-01' || to > '2014-06-30' || from > to) {
    throw new Error('Chọn khoảng ngày hợp lệ trong tháng 1–6/2014.');
  }
  const start = new Date(from + 'T00:00:00Z');
  const end = new Date(to + 'T00:00:00Z');
  if (start.toISOString().slice(0, 10) !== from || end.toISOString().slice(0, 10) !== to) {
    throw new Error('Ngày đã chọn không hợp lệ.');
  }
  if ((end - start) / 86400000 >= 31) throw new Error('Mỗi lần xem tối đa 31 ngày.');
  return new URLSearchParams({ start: from + 'T00:00:00', end: nextDay(to) + 'T00:00:00' }).toString();
}

export function dailyEnergy(readings) {
  const days = new Map();
  for (const row of readings) {
    const day = row.source_local_time.slice(0, 10);
    if (!days.has(day)) days.set(day, { label: day, value: 0, excluded: false, count: 0 });
    const item = days.get(day);
    if (!row.consumption_evaluation_eligible) item.excluded = true;
    else { item.value += Number(row.energy_kwh); item.count += 1; }
  }
  return [...days.values()].map(day => ({ ...day, value: day.excluded ? null : day.value }));
}

export async function allReadings(request, meter, query, signal) {
  const rows = [];
  let cursor = -1;
  // At most 31 * 96 readings per meter. Fetch every page before drawing the full-period chart.
  for (let page = 0; page < 4; page++) {
    const result = await request(`/meters/${encodeURIComponent(meter)}/readings?${query}&limit=1000&after_ms=${cursor}`, { signal });
    rows.push(...result.items);
    if (result.next_after_ms === null) return rows;
    if (result.next_after_ms <= cursor) throw new Error('Không thể tải trang số đo tiếp theo.');
    cursor = result.next_after_ms;
  }
  throw new Error('Số đo vượt quá khoảng thời gian được hỗ trợ.');
}

export async function apiRequest(path, { token, ...options } = {}) {
  let response;
  try {
    response = await fetch(path, { ...options, headers: {
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...options.headers,
      ...(token?.session ? {'X-Energy-Session':token.session} : token ? { Authorization: `Bearer ${token}` } : {}),
    }, cache: 'no-store' });
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new Error('Chưa kết nối được hệ thống. Hãy kiểm tra máy chủ rồi thử lại.');
  }
  if (!response.ok) {
    const messages = {
      401: 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.',
      404: 'Công tơ này không còn nằm trong phạm vi được phép xem.',
      409: 'Ghi chú đã thay đổi ở phiên khác. Bấm “Xem cảnh báo” để đọc bản mới nhất.',
      422: 'Khoảng thời gian hoặc thông tin nhập chưa hợp lệ.',
      429: 'Đã thử đăng nhập nhiều lần. Vui lòng chờ một phút.',
      503: 'Dữ liệu tạm thời chưa truy cập được. Vui lòng thử lại sau.',
    };
    const error = new Error(messages[response.status] || 'Chưa thực hiện được yêu cầu. Vui lòng thử lại.');
    error.status = response.status;
    throw error;
  }
  return response.status === 204 ? null : response.json();
}
