import { useEffect, useMemo, useState } from "react";
import { GoogleMap, InfoWindow, MarkerF, useJsApiLoader } from "@react-google-maps/api";

const API_BASE_URL = import.meta.env.VITE_BACKEND_BASE_URL || "http://localhost:8000";
const GOOGLE_MAPS_API_KEY = import.meta.env.VITE_GOOGLE_MAPS_API_KEY || "";
const PAGE_SIZE = 10;

const REGION_OPTIONS = {
  서울특별시: ["강남구", "강동구", "강북구", "강서구", "관악구", "광진구", "구로구", "금천구", "노원구", "도봉구", "동대문구", "동작구", "마포구", "서대문구", "서초구", "성동구", "성북구", "송파구", "양천구", "영등포구", "용산구", "은평구", "종로구", "중구", "중랑구"],
  부산광역시: ["강서구", "금정구", "기장군", "남구", "동구", "동래구", "부산진구", "북구", "사상구", "사하구", "서구", "수영구", "연제구", "영도구", "중구", "해운대구"],
  대구광역시: ["군위군", "남구", "달서구", "달성군", "동구", "북구", "서구", "수성구", "중구"],
  인천광역시: ["강화군", "계양구", "미추홀구", "남동구", "동구", "부평구", "서구", "연수구", "옹진군", "중구"],
  광주광역시: ["광산구", "남구", "동구", "북구", "서구"],
  대전광역시: ["대덕구", "동구", "서구", "유성구", "중구"],
  울산광역시: ["남구", "동구", "북구", "울주군", "중구"],
  세종특별자치시: ["세종특별자치시"],
  경기도: ["고양시", "과천시", "광명시", "광주시", "구리시", "군포시", "김포시", "남양주시", "부천시", "성남시", "수원시", "시흥시", "안산시", "안양시", "용인시", "의왕시", "의정부시", "파주시", "평택시", "하남시", "화성시"],
  강원특별자치도: ["강릉시", "고성군", "동해시", "삼척시", "속초시", "양구군", "양양군", "영월군", "원주시", "인제군", "정선군", "철원군", "춘천시", "태백시", "평창군", "홍천군", "화천군", "횡성군"],
  충청북도: ["괴산군", "단양군", "보은군", "영동군", "옥천군", "음성군", "제천시", "증평군", "진천군", "청주시", "충주시"],
  충청남도: ["계룡시", "공주시", "금산군", "논산시", "당진시", "보령시", "부여군", "서산시", "서천군", "아산시", "예산군", "천안시", "청양군", "태안군", "홍성군"],
  전북특별자치도: ["고창군", "군산시", "김제시", "남원시", "무주군", "부안군", "순창군", "완주군", "익산시", "임실군", "장수군", "전주시", "정읍시", "진안군"],
  전라남도: ["강진군", "고흥군", "곡성군", "광양시", "구례군", "나주시", "담양군", "목포시", "무안군", "보성군", "순천시", "신안군", "여수시", "영광군", "영암군", "완도군", "장성군", "장흥군", "진도군", "함평군", "해남군", "화순군"],
  경상북도: ["경산시", "경주시", "고령군", "구미시", "김천시", "문경시", "봉화군", "상주시", "성주군", "안동시", "영덕군", "영양군", "영주시", "영천시", "예천군", "울릉군", "울진군", "의성군", "청도군", "청송군", "칠곡군", "포항시"],
  경상남도: ["거제시", "거창군", "고성군", "김해시", "남해군", "밀양시", "사천시", "산청군", "양산시", "의령군", "진주시", "창녕군", "창원시", "통영시", "하동군", "함안군", "함양군", "합천군"],
  제주특별자치도: ["서귀포시", "제주시"],
};

const DAY_OPTIONS = [
  { value: "", label: "요일 선택" },
  { value: "1", label: "월요일" },
  { value: "2", label: "화요일" },
  { value: "3", label: "수요일" },
  { value: "4", label: "목요일" },
  { value: "5", label: "금요일" },
  { value: "6", label: "토요일" },
  { value: "7", label: "일요일" },
  { value: "8", label: "공휴일" },
];

const defaultCenter = { lat: 37.5665, lng: 126.978 };

function buildQuery(filters, pageNo, currentLocation) {
  const params = new URLSearchParams({
    Q0: filters.openNowOnly ? "" : filters.Q0,
    Q1: filters.openNowOnly ? "" : filters.Q1,
    QT: filters.QT,
    QN: filters.QN,
    pageNo: String(pageNo),
    numOfRows: String(PAGE_SIZE),
  });

  if (filters.openNowOnly) {
    params.set("openNow", "1");
    params.set("radiusKm", "5");
  }

  if (currentLocation?.lat && currentLocation?.lon) {
    params.set("lat", String(currentLocation.lat));
    params.set("lon", String(currentLocation.lon));
  }

  return params.toString();
}

function formatOperatingHours(operatingHours) {
  if (!operatingHours || operatingHours.start === "-") {
    return "운영시간 정보 없음";
  }
  return `${operatingHours.label} ${operatingHours.start} - ${operatingHours.end}`;
}

function getStatusTone(pharmacy) {
  const hours = pharmacy?.operatingHours;
  if (!hours || hours.start === "-" || hours.end === "-") {
    return { label: "시간 미확인", tone: "unknown" };
  }

  const [endHour, endMinute] = hours.end.split(":").map(Number);
  const now = new Date();
  const currentMinutes = now.getHours() * 60 + now.getMinutes();
  const endMinutes = endHour * 60 + endMinute;

  if (hours.start === "00:00" && hours.end === "24:00") {
    return { label: "24 HOURS", tone: "all-day" };
  }

  if (endMinutes - currentMinutes <= 60 && endMinutes - currentMinutes >= 0) {
    return { label: "CLOSING SOON", tone: "closing" };
  }

  return { label: "OPEN NOW", tone: "open" };
}

function App() {
  const [filters, setFilters] = useState({
    Q0: "서울특별시",
    Q1: "종로구",
    QT: "",
    QN: "",
    openNowOnly: false,
  });
  const [pageNo, setPageNo] = useState(1);
  const [pharmacies, setPharmacies] = useState([]);
  const [selectedPharmacy, setSelectedPharmacy] = useState(null);
  const [nearestPharmacy, setNearestPharmacy] = useState(null);
  const [currentLocation, setCurrentLocation] = useState(null);
  const [meta, setMeta] = useState({ totalCount: 0, pageNo: 1, numOfRows: PAGE_SIZE });
  const [status, setStatus] = useState({ loading: false, error: "", empty: "" });

  const { isLoaded } = useJsApiLoader({
    id: "google-map-script",
    googleMapsApiKey: GOOGLE_MAPS_API_KEY,
  });

  const regionList = useMemo(() => Object.keys(REGION_OPTIONS), []);
  const districtList = useMemo(
    () => REGION_OPTIONS[filters.Q0] || [],
    [filters.Q0],
  );

  async function fetchPharmacies(nextPage = pageNo, location = currentLocation, nextFilters = filters) {
    setStatus({ loading: true, error: "", empty: "" });

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/pharmacies?${buildQuery(nextFilters, nextPage, location)}`,
      );
      const payload = await response.json();

      if (!response.ok || !payload.ok) {
        setStatus({ loading: false, error: payload.message || "데이터를 불러올 수 없습니다.", empty: "" });
        setPharmacies([]);
        setNearestPharmacy(null);
        return;
      }

      setPharmacies(payload.items || []);
      setNearestPharmacy(payload.nearest || null);
      setMeta({
        totalCount: payload.totalCount || 0,
        pageNo: payload.pageNo || nextPage,
        numOfRows: payload.numOfRows || PAGE_SIZE,
      });
      setSelectedPharmacy(payload.nearest || payload.items?.[0] || null);

      if (!payload.items || payload.items.length === 0) {
        setStatus({ loading: false, error: "", empty: "검색 결과 없음" });
        return;
      }

      setStatus({ loading: false, error: "", empty: "" });
    } catch (error) {
      setStatus({ loading: false, error: "데이터를 불러올 수 없습니다.", empty: "" });
      setPharmacies([]);
      setNearestPharmacy(null);
      console.error("Fetch pharmacies failed", error);
    }
  }

  useEffect(() => {
    fetchPharmacies(1);
  }, []);

  const totalPages = Math.max(1, Math.ceil(meta.totalCount / PAGE_SIZE));

  const mapCenter = useMemo(() => {
    if (selectedPharmacy?.wgs84Lat && selectedPharmacy?.wgs84Lon) {
      return { lat: selectedPharmacy.wgs84Lat, lng: selectedPharmacy.wgs84Lon };
    }
    if (currentLocation) {
      return { lat: currentLocation.lat, lng: currentLocation.lon };
    }
    return defaultCenter;
  }, [selectedPharmacy, currentLocation]);

  function handleRegionChange(event) {
    const nextQ0 = event.target.value;
    const nextDistrict = REGION_OPTIONS[nextQ0]?.[0] || "";
    setFilters((prev) => ({ ...prev, Q0: nextQ0, Q1: nextDistrict }));
    setPageNo(1);
  }

  function handleSearchSubmit(event) {
    event.preventDefault();
    const nextFilters = { ...filters, openNowOnly: false };
    setFilters(nextFilters);
    setPageNo(1);
    fetchPharmacies(1, currentLocation, nextFilters);
  }

  function handleOpenNowSearch() {
    if (!navigator.geolocation) {
      setStatus({ loading: false, error: "현재 위치를 확인할 수 없습니다.", empty: "" });
      return;
    }

    setStatus({ loading: true, error: "", empty: "" });
    navigator.geolocation.getCurrentPosition(
      async (position) => {
        const dayCode = String(((new Date().getDay() + 6) % 7) + 1);
        const location = {
          lat: position.coords.latitude,
          lon: position.coords.longitude,
        };
        const nextFilters = {
          ...filters,
          QT: dayCode,
          openNowOnly: true,
        };
        setFilters(nextFilters);
        setCurrentLocation(location);
        setPageNo(1);
        fetchPharmacies(1, location, nextFilters);
      },
      () => {
        setStatus({ loading: false, error: "현재 위치를 확인할 수 없습니다.", empty: "" });
      },
      {
        enableHighAccuracy: true,
        timeout: 10000,
      },
    );
  }

  function handlePageChange(nextPage) {
    setPageNo(nextPage);
    fetchPharmacies(nextPage, currentLocation, filters);
  }

  const resultSummary = filters.openNowOnly
    ? `현재 위치 기준 5km 이내 영업중 약국 ${meta.totalCount}곳`
    : `${filters.Q1 || filters.Q0 || "선택 지역"}에서 ${meta.totalCount}개 약국 검색`;

  return (
    <div className="dashboard-shell">
      <aside className="sidebar">
        <div className="brand-block">
          <h1>PharmaFind</h1>
          <p>MEDICAL PORTAL</p>
        </div>

        <form className="sidebar-form" onSubmit={handleSearchSubmit}>
          <div className="filter-section">
            <p className="section-label">LOCATION FILTERS</p>
            <label>
              <select value={filters.Q0} onChange={handleRegionChange}>
                {regionList.map((region) => (
                  <option key={region} value={region}>
                    {region}
                  </option>
                ))}
              </select>
            </label>

            <label>
              <select
                value={filters.Q1}
                onChange={(event) => setFilters((prev) => ({ ...prev, Q1: event.target.value }))}
              >
                {districtList.map((district) => (
                  <option key={district} value={district}>
                    {district}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="filter-section">
            <p className="section-label">OPERATING DAY</p>
            <div className="day-grid">
              {DAY_OPTIONS.slice(1).map((day) => (
                <button
                  key={day.value}
                  type="button"
                  className={`day-chip${filters.QT === day.value ? " active" : ""}`}
                  onClick={() => setFilters((prev) => ({ ...prev, QT: day.value }))}
                >
                  {day.label.replace("요일", "").replace("공휴일", "Hol")}
                </button>
              ))}
            </div>
          </div>

          <div className="filter-section">
            <p className="section-label">PHARMACY NAME</p>
            <label>
              <input
                type="text"
                value={filters.QN}
                placeholder="e.g. Samsung Pharmacy"
                onChange={(event) => setFilters((prev) => ({ ...prev, QN: event.target.value }))}
              />
            </label>
          </div>

          <div className="action-stack">
            <button type="submit" className="search-button">
              Search Now
            </button>
            <button type="button" className="nearby-button" onClick={handleOpenNowSearch}>
              Nearby 5km
            </button>
          </div>
        </form>

        <div className="sidebar-footer">
          <button type="button" className="footer-link">Support</button>
          <button type="button" className="footer-link">Settings</button>
        </div>
      </aside>

      <main className="results-column">
        <header className="results-header">
          <div>
            <h2>Search Results</h2>
            <p>{resultSummary}</p>
          </div>
          <div className="header-pill">{filters.openNowOnly ? "OPEN MODE" : "FILTERS"}</div>
        </header>

        <div className="status-inline">
          {status.loading && <p>데이터를 불러오는 중입니다.</p>}
          {status.error && <p className="status-error">{status.error}</p>}
          {!status.error && status.empty && <p>{status.empty}</p>}
        </div>

        <section className="results-list">
          {pharmacies.map((pharmacy) => {
            const isNearest = nearestPharmacy?.hpid === pharmacy.hpid;
            const isSelected = selectedPharmacy?.hpid === pharmacy.hpid;
            const statusTone = getStatusTone(pharmacy);

            return (
              <button
                type="button"
                key={pharmacy.hpid}
                className={`result-card${isSelected ? " selected" : ""}`}
                onClick={() => setSelectedPharmacy(pharmacy)}
              >
                <div className="result-top">
                  <div>
                    <h3>{pharmacy.dutyName}</h3>
                    {isNearest && (
                      <p className="nearest-copy">
                        현재 위치 기준 {nearestPharmacy?.distanceKm ?? pharmacy.distanceKm ?? "-"}km
                      </p>
                    )}
                  </div>
                  <span className={`status-badge ${statusTone.tone}`}>
                    {isNearest ? "NEARBY" : statusTone.label}
                  </span>
                </div>

                <div className="meta-line">
                  <span className="meta-icon">●</span>
                  <span>{pharmacy.dutyAddr}</span>
                </div>
                <div className="meta-line">
                  <span className="meta-icon">●</span>
                  <span>{pharmacy.dutyTel1}</span>
                </div>
                <div className="meta-line">
                  <span className="meta-icon">●</span>
                  <span>{formatOperatingHours(pharmacy.operatingHours)}</span>
                </div>
              </button>
            );
          })}
        </section>

        <nav className="pagination-bar" aria-label="페이지네이션">
          <button
            type="button"
            className="pagination-arrow"
            disabled={pageNo <= 1}
            onClick={() => handlePageChange(pageNo - 1)}
          >
            ‹
          </button>
          <div className="pagination-numbers">
            <span className="page-current">{pageNo}</span>
            <span>{Math.min(totalPages, pageNo + 1)}</span>
            <span>{Math.min(totalPages, pageNo + 2)}</span>
            <span>...</span>
            <span>{totalPages}</span>
          </div>
          <button
            type="button"
            className="pagination-arrow"
            disabled={pageNo >= totalPages}
            onClick={() => handlePageChange(pageNo + 1)}
          >
            ›
          </button>
        </nav>
      </main>

      <aside className="map-column">
        <div className="map-toolbar">
          <button type="button" className="map-mode active">Map</button>
          <button type="button" className="map-mode" disabled>Satellite</button>
        </div>

        <div className="map-stage">
          {isLoaded ? (
            <GoogleMap
              mapContainerStyle={{ width: "100%", height: "100%" }}
              center={mapCenter}
              zoom={14}
              options={{
                disableDefaultUI: true,
                zoomControl: true,
              }}
            >
              {currentLocation && (
                <MarkerF
                  position={{ lat: currentLocation.lat, lng: currentLocation.lon }}
                  icon={{
                    path: window.google.maps.SymbolPath.CIRCLE,
                    scale: 8,
                    fillColor: "#0f766e",
                    fillOpacity: 1,
                    strokeColor: "#ffffff",
                    strokeWeight: 2,
                  }}
                />
              )}
              {pharmacies.map((pharmacy) =>
                pharmacy.wgs84Lat && pharmacy.wgs84Lon ? (
                  <MarkerF
                    key={pharmacy.hpid}
                    position={{ lat: pharmacy.wgs84Lat, lng: pharmacy.wgs84Lon }}
                    onClick={() => setSelectedPharmacy(pharmacy)}
                  />
                ) : null,
              )}
              {selectedPharmacy?.wgs84Lat && selectedPharmacy?.wgs84Lon && (
                <InfoWindow
                  position={{
                    lat: selectedPharmacy.wgs84Lat,
                    lng: selectedPharmacy.wgs84Lon,
                  }}
                  onCloseClick={() => setSelectedPharmacy(null)}
                >
                  <div className="info-window">
                    <strong>{selectedPharmacy.dutyName}</strong>
                    <p>{selectedPharmacy.dutyAddr}</p>
                  </div>
                </InfoWindow>
              )}
            </GoogleMap>
          ) : (
            <div className="map-loading">구글 맵을 불러오는 중입니다.</div>
          )}
        </div>

        <div className="map-legend">
          <span><i className="legend-dot open" />Open</span>
          <span><i className="legend-dot closing" />Closing Soon</span>
          <span><i className="legend-dot all-day" />24 Hours</span>
        </div>
      </aside>
    </div>
  );
}

export default App;
