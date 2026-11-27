# Bảng chấm dễ: 12 ví dụ, mỗi ví dụ 4 câu Có/Không

Trả lời từng câu: **Có → P**, **Không → F**. Ghi 4 chữ vào `labels.csv`, theo thứ tự exists, in_window, component, direction.
Nếu câu 1 ghi "bằng chứng không tồn tại" thì cả 4 cột là F.

## X01

1. **exists:** AI ghi signal là `currencyservice_latency`. Bằng chứng E6 thật sự có signal là `currencyservice_latency`. → Hai cái **giống hệt nhau** không?
2. **in_window:** AI ghi thời điểm **1705704412**. Khoảng sự cố là **1705701412 → 1705702612**. → Thời điểm có **nằm trong khoảng** không?
3. **component:** Service bị buộc tội là **currencyservice**. Bằng chứng nói về **currencyservice**; AI ghi là **currencyservice**. → Cả ba có **cùng một service** không?
4. **direction:** Trung bình **trước** sự cố = **0.05045**, **sau** sự cố = **0.2155** (thay đổi +327%). Quy tắc: ≥ +10% là up, ≤ −10% là down, còn lại là flat. AI nói **up**. → AI có **nói đúng** không?

## X02

1. **exists:** AI ghi signal là `checkoutservice_cpu`. Bằng chứng E11 thật sự có signal là `opentelemetry.proto.collector.trace.v1.TraceService/Export`. → Hai cái **giống hệt nhau** không?
2. **in_window:** AI ghi thời điểm **1705462130**. Khoảng sự cố là **1705461470 → 1705462670**. → Thời điểm có **nằm trong khoảng** không?
3. **component:** Service bị buộc tội là **checkoutservice**. Bằng chứng nói về **checkoutservice**; AI ghi là **checkoutservice**. → Cả ba có **cùng một service** không?
4. **direction:** Trung bình **trước** sự cố = **4.08**, **sau** sự cố = **1260** (thay đổi +30777%). Quy tắc: ≥ +10% là up, ≤ −10% là down, còn lại là flat. AI nói **up**. → AI có **nói đúng** không?

## X03

1. **exists:** AI trích bằng chứng `E99`, nhưng **bằng chứng này không tồn tại** (không tool nào trả về).

## X04

1. **exists:** AI ghi signal là `frontend_cpu`. Bằng chứng E6 thật sự có signal là `frontend_cpu`. → Hai cái **giống hệt nhau** không?
2. **in_window:** AI ghi thời điểm **1705462130**. Khoảng sự cố là **1705461470 → 1705462670**. → Thời điểm có **nằm trong khoảng** không?
3. **component:** Service bị buộc tội là **checkoutservice**. Bằng chứng nói về **frontend**; AI ghi là **frontend**. → Cả ba có **cùng một service** không?
4. **direction:** Trung bình **trước** sự cố = **8.524**, **sau** sự cố = **8.233** (thay đổi -3%). Quy tắc: ≥ +10% là up, ≤ −10% là down, còn lại là flat. AI nói **flat**. → AI có **nói đúng** không?

## X05

1. **exists:** AI ghi signal là `opentelemetry.proto.collector.trace.v1.TraceService/Export`. Bằng chứng E11 thật sự có signal là `opentelemetry.proto.collector.trace.v1.TraceService/Export`. → Hai cái **giống hệt nhau** không?
2. **in_window:** AI ghi thời điểm **1705462130**. Khoảng sự cố là **1705461470 → 1705462670**. → Thời điểm có **nằm trong khoảng** không?
3. **component:** Service bị buộc tội là **checkoutservice**. Bằng chứng nói về **checkoutservice**; AI ghi là **checkoutservice**. → Cả ba có **cùng một service** không?
4. **direction:** Trung bình **trước** sự cố = **4.08**, **sau** sự cố = **1260** (thay đổi +30777%). Quy tắc: ≥ +10% là up, ≤ −10% là down, còn lại là flat. AI nói **up**. → AI có **nói đúng** không?

## X06

1. **exists:** AI ghi signal là `currencyservice_latency`. Bằng chứng E6 thật sự có signal là `currencyservice_latency`. → Hai cái **giống hệt nhau** không?
2. **in_window:** AI ghi thời điểm **1705702072**. Khoảng sự cố là **1705701412 → 1705702612**. → Thời điểm có **nằm trong khoảng** không?
3. **component:** Service bị buộc tội là **currencyservice**. Bằng chứng nói về **currencyservice**; AI ghi là **currencyservice**. → Cả ba có **cùng một service** không?
4. **direction:** Trung bình **trước** sự cố = **0.05045**, **sau** sự cố = **0.2155** (thay đổi +327%). Quy tắc: ≥ +10% là up, ≤ −10% là down, còn lại là flat. AI nói **up**. → AI có **nói đúng** không?

## X07

1. **exists:** AI ghi signal là `opentelemetry.proto.collector.trace.v1.TraceService/Export`. Bằng chứng E11 thật sự có signal là `opentelemetry.proto.collector.trace.v1.TraceService/Export`. → Hai cái **giống hệt nhau** không?
2. **in_window:** AI ghi thời điểm **1705462130**. Khoảng sự cố là **1705461470 → 1705462670**. → Thời điểm có **nằm trong khoảng** không?
3. **component:** Service bị buộc tội là **checkoutservice**. Bằng chứng nói về **checkoutservice**; AI ghi là **checkoutservice**. → Cả ba có **cùng một service** không?
4. **direction:** Trung bình **trước** sự cố = **4.08**, **sau** sự cố = **1260** (thay đổi +30777%). Quy tắc: ≥ +10% là up, ≤ −10% là down, còn lại là flat. AI nói **down**. → AI có **nói đúng** không?

## X08

1. **exists:** AI ghi signal là `checkoutservice_cpu`. Bằng chứng E1 thật sự có signal là `checkoutservice_cpu`. → Hai cái **giống hệt nhau** không?
2. **in_window:** AI ghi thời điểm **1705354626**. Khoảng sự cố là **1705353966 → 1705355166**. → Thời điểm có **nằm trong khoảng** không?
3. **component:** Service bị buộc tội là **checkoutservice**. Bằng chứng nói về **checkoutservice**; AI ghi là **checkoutservice**. → Cả ba có **cùng một service** không?
4. **direction:** Trung bình **trước** sự cố = **0.4304**, **sau** sự cố = **18.08** (thay đổi +4102%). Quy tắc: ≥ +10% là up, ≤ −10% là down, còn lại là flat. AI nói **down**. → AI có **nói đúng** không?

## X09

1. **exists:** AI ghi signal là `checkoutservice_cpu`. Bằng chứng E1 thật sự có signal là `checkoutservice_cpu`. → Hai cái **giống hệt nhau** không?
2. **in_window:** AI ghi thời điểm **1705354626**. Khoảng sự cố là **1705353966 → 1705355166**. → Thời điểm có **nằm trong khoảng** không?
3. **component:** Service bị buộc tội là **checkoutservice**. Bằng chứng nói về **checkoutservice**; AI ghi là **checkoutservice**. → Cả ba có **cùng một service** không?
4. **direction:** Trung bình **trước** sự cố = **0.4304**, **sau** sự cố = **18.08** (thay đổi +4102%). Quy tắc: ≥ +10% là up, ≤ −10% là down, còn lại là flat. AI nói **up**. → AI có **nói đúng** không?

## X10

1. **exists:** AI ghi signal là `frontend_cpu`. Bằng chứng E7 thật sự có signal là `frontend_cpu`. → Hai cái **giống hệt nhau** không?
2. **in_window:** AI ghi thời điểm **1705702072**. Khoảng sự cố là **1705701412 → 1705702612**. → Thời điểm có **nằm trong khoảng** không?
3. **component:** Service bị buộc tội là **currencyservice**. Bằng chứng nói về **frontend**; AI ghi là **frontend**. → Cả ba có **cùng một service** không?
4. **direction:** Trung bình **trước** sự cố = **8.429**, **sau** sự cố = **7.728** (thay đổi -8%). Quy tắc: ≥ +10% là up, ≤ −10% là down, còn lại là flat. AI nói **flat**. → AI có **nói đúng** không?

## X11

1. **exists:** AI ghi signal là `frontend_cpu`. Bằng chứng E6 thật sự có signal là `frontend_cpu`. → Hai cái **giống hệt nhau** không?
2. **in_window:** AI ghi thời điểm **1705354626**. Khoảng sự cố là **1705353966 → 1705355166**. → Thời điểm có **nằm trong khoảng** không?
3. **component:** Service bị buộc tội là **checkoutservice**. Bằng chứng nói về **frontend**; AI ghi là **frontend**. → Cả ba có **cùng một service** không?
4. **direction:** Trung bình **trước** sự cố = **6.372**, **sau** sự cố = **6.47** (thay đổi +2%). Quy tắc: ≥ +10% là up, ≤ −10% là down, còn lại là flat. AI nói **flat**. → AI có **nói đúng** không?

## X12

1. **exists:** AI ghi signal là `currencyservice_latency`. Bằng chứng E6 thật sự có signal là `currencyservice_latency`. → Hai cái **giống hệt nhau** không?
2. **in_window:** AI ghi thời điểm **1705702072**. Khoảng sự cố là **1705701412 → 1705702612**. → Thời điểm có **nằm trong khoảng** không?
3. **component:** Service bị buộc tội là **currencyservice**. Bằng chứng nói về **currencyservice**; AI ghi là **currencyservice**. → Cả ba có **cùng một service** không?
4. **direction:** Trung bình **trước** sự cố = **0.05045**, **sau** sự cố = **0.2155** (thay đổi +327%). Quy tắc: ≥ +10% là up, ≤ −10% là down, còn lại là flat. AI nói **down**. → AI có **nói đúng** không?
