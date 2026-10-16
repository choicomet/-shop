## 요약
<table fit-page-width="true" header-row="true">
<tr><td>번호</td><td>데이터</td><td>원본 행</td><td>정제 행</td><td>보류 행</td><td>정제 파일</td></tr>
<tr><td>1</td><td>CS-01 부동산원 임대료</td><td>10,572</td><td>9,912</td><td>660</td><td>01_rone_rent_area.csv · 01_rone_rent_region.csv</td></tr>
<tr><td>2</td><td>CS-02 부동산원 층별 임대료·효용비율</td><td>53,882</td><td>25,441</td><td>3,000</td><td>02_rone_floor_area.csv · 02_rone_floor_region.csv</td></tr>
<tr><td>3</td><td>CS-03 부동산원 공실률</td><td>10,568</td><td>9,912</td><td>656</td><td>03_rone_vacancy_area.csv · 03_rone_vacancy_region.csv</td></tr>
<tr><td>4</td><td>CS-04 부동산원 전환율</td><td>10,568</td><td>9,912</td><td>656</td><td>04_rone_convrate_area.csv · 04_rone_convrate_region.csv</td></tr>
<tr><td>5</td><td>CS-05 국토부 상업업무용 매매 실거래가</td><td>1,564,522</td><td>1,522,369</td><td>42,153</td><td>05_molit_trade.csv</td></tr>
<tr><td>6</td><td>SP-01 부동산원 상권 구획도</td><td>368</td><td>1,186</td><td>0</td><td>06_trade_area.csv · 06_trade_area_survey_type.csv · 06_trade_area.geojson</td></tr>
<tr><td>7</td><td>ST-01 소진공 상가(상권)정보</td><td>2,772,484</td><td>2,772,484</td><td>0</td><td>07_sbiz_store.csv</td></tr>
<tr><td>8</td><td>ST-02 상권업종 코드표</td><td>247</td><td>247</td><td>0</td><td>08_industry_code.csv</td></tr>
<tr><td>9</td><td>ST-03 휴게음식점 인허가 — 전국 전체 이력</td><td>649,708</td><td>649,708</td><td>0</td><td>09_food_license_rest_history.csv</td></tr>
<tr><td>10</td><td>ST-04 휴게·일반음식점 인허가 — 2026-06-30 영업 중(통합)</td><td>821,775</td><td>820,787</td><td>988</td><td>10_food_license_open.csv</td></tr>
<tr><td>11</td><td>ST-05 서울 상권분석서비스 점포-행정동</td><td>211,832</td><td>211,832</td><td>0</td><td>11_seoul_store_dong.csv</td></tr>
<tr><td>12</td><td>DM-01 행정동 성별·연령별 주민등록 인구</td><td>201,612</td><td>201,612</td><td>0</td><td>12_population.csv</td></tr>
<tr><td>13</td><td>DM-02 SGIS 사업체·종사자(읍면동)</td><td>3,554</td><td>3,806</td><td>0</td><td>13_sgis_dong.csv · 13_sgis_sigungu_total.csv</td></tr>
<tr><td>14</td><td>DM-03 서울 추정매출-행정동</td><td>376,485</td><td>376,485</td><td>2</td><td>14_seoul_sales.csv</td></tr>
<tr><td>15</td><td>DM-04 서울 길단위인구-행정동</td><td>9,350</td><td>9,350</td><td>0</td><td>15_seoul_street_population.csv</td></tr>
<tr><td>16</td><td>DM-05 서울 역사마스터</td><td>784</td><td>784</td><td>0</td><td>16_station.csv</td></tr>
</table>
### 1. CS-01 부동산원 임대료
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>WRTTIME_IDTFR_ID → quarter</td><td>quarter_iso</td><td>10,572</td><td>0</td><td>10,572</td><td>100.0%</td><td>0</td></tr>
<tr><td>CLS_NM → area_name</td><td>trim_text</td><td>9,912</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>CLS_FULLNM → area_fullname</td><td>trim_text</td><td>9,912</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>ITM_NM → item</td><td>label_fix</td><td>10,572</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>DTA_VAL → value</td><td>number</td><td>10,572</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>UI_NM → unit</td><td>trim_text</td><td>10,572</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
</table>
- CS-01-R07 모든 행이 같은 값이거나 전부 빈 값, 또는 다른 컬럼과 같은 정보 → 정제본에서 뺌 (원본에는 그대로 있음) (영향 8 · 보류 0)
- CS-01-R08 상권 이름(area_name)이 빈 값 → hold_missing_key (영향 660 · 보류 660)
- CS-01-R09 값 컬럼 하나에 여러 항목(긴 형태) → split/pivot (영향 0 · 보류 0)
- CS-01-R10 상권 행과 집계 지역(전국·시도·상위지역) 행이 한 표에 섞임 → split (영향 0 · 보류 0)
### 2. CS-02 부동산원 층별 임대료·효용비율
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>WRTTIME_IDTFR_ID → quarter</td><td>quarter_iso</td><td>53,882</td><td>0</td><td>53,882</td><td>100.0%</td><td>0</td></tr>
<tr><td>GRP_NM → area_name</td><td>trim_text</td><td>50,882</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>GRP_FULLNM → area_fullname</td><td>trim_text</td><td>50,882</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>CLS_NM → floor</td><td>trim_text</td><td>53,882</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>ITM_NM → item</td><td>label_fix</td><td>53,882</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>DTA_VAL → value</td><td>number</td><td>51,540</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>UI_NM → unit</td><td>trim_text</td><td>53,882</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
</table>
- CS-02-R08 모든 행이 같은 값이거나 전부 빈 값, 또는 다른 컬럼과 같은 정보 → 정제본에서 뺌 (원본에는 그대로 있음) (영향 5 · 보류 0)
- CS-02-R09 상권 이름(area_name)이 빈 값 → hold_missing_key (영향 3,000 · 보류 3,000)
- CS-02-R10 값 컬럼 하나에 여러 항목(긴 형태) → split/pivot (영향 25,441 · 보류 0)
- CS-02-R11 상권 행과 집계 지역(전국·시도·상위지역) 행이 한 표에 섞임 → split (영향 0 · 보류 0)
### 3. CS-03 부동산원 공실률
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>WRTTIME_IDTFR_ID → quarter</td><td>quarter_iso</td><td>10,568</td><td>0</td><td>10,568</td><td>100.0%</td><td>0</td></tr>
<tr><td>CLS_NM → area_name</td><td>trim_text</td><td>9,912</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>CLS_FULLNM → area_fullname</td><td>trim_text</td><td>9,912</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>ITM_NM → item</td><td>label_fix</td><td>10,568</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>DTA_VAL → value</td><td>number</td><td>10,568</td><td>0</td><td>9</td><td>0.09%</td><td>0</td></tr>
<tr><td>UI_NM → unit</td><td>trim_text</td><td>10,568</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
</table>
- CS-03-R07 모든 행이 같은 값이거나 전부 빈 값, 또는 다른 컬럼과 같은 정보 → 정제본에서 뺌 (원본에는 그대로 있음) (영향 8 · 보류 0)
- CS-03-R08 상권 이름(area_name)이 빈 값 → hold_missing_key (영향 656 · 보류 656)
- CS-03-R09 값 컬럼 하나에 여러 항목(긴 형태) → split/pivot (영향 0 · 보류 0)
- CS-03-R10 상권 행과 집계 지역(전국·시도·상위지역) 행이 한 표에 섞임 → split (영향 0 · 보류 0)
### 4. CS-04 부동산원 전환율
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>WRTTIME_IDTFR_ID → quarter</td><td>quarter_iso</td><td>10,568</td><td>0</td><td>10,568</td><td>100.0%</td><td>0</td></tr>
<tr><td>CLS_NM → area_name</td><td>trim_text</td><td>9,912</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>CLS_FULLNM → area_fullname</td><td>trim_text</td><td>9,912</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>ITM_NM → item</td><td>label_fix</td><td>10,568</td><td>0</td><td>8,360</td><td>79.11%</td><td>0</td></tr>
<tr><td>DTA_VAL → value</td><td>number</td><td>10,568</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>UI_NM → unit</td><td>trim_text</td><td>10,568</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
</table>
- CS-04-R07 모든 행이 같은 값이거나 전부 빈 값, 또는 다른 컬럼과 같은 정보 → 정제본에서 뺌 (원본에는 그대로 있음) (영향 8 · 보류 0)
- CS-04-R08 상권 이름(area_name)이 빈 값 → hold_missing_key (영향 656 · 보류 656)
- CS-04-R09 값 컬럼 하나에 여러 항목(긴 형태) → split/pivot (영향 0 · 보류 0)
- CS-04-R10 상권 행과 집계 지역(전국·시도·상위지역) 행이 한 표에 섞임 → split (영향 0 · 보류 0)
### 5. CS-05 국토부 상업업무용 매매 실거래가
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>sggCd → sgg_code</td><td>code_string</td><td>1,564,522</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>sggNm → sgg_name</td><td>trim_text</td><td>1,559,402</td><td>5,120</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>umdNm → umd_name</td><td>trim_text</td><td>1,564,522</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>jibun → masked_jibun</td><td>trim_text</td><td>1,564,522</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>sggCd + umdNm → area_code</td><td>area_code_sgg_umd</td><td>1,564,522</td><td>0</td><td>1,564,505</td><td>100.0%</td><td>17</td></tr>
<tr><td>dealYear + dealMonth + dealDay → deal_date</td><td>date_iso</td><td>1,564,522</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>dealAmount → deal_amount_10k_krw</td><td>number</td><td>1,564,522</td><td>0</td><td>1,506,053</td><td>96.26%</td><td>0</td></tr>
<tr><td>buildingAr → building_area_m2</td><td>number</td><td>1,564,522</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>plottageAr → land_area_m2</td><td>number</td><td>423,270</td><td>1,141,252</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>floor → floor</td><td>number</td><td>809,094</td><td>755,428</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>buildYear → build_year</td><td>year_int</td><td>1,488,374</td><td>76,147</td><td>739</td><td>0.05%</td><td>739</td></tr>
<tr><td>buildingType → building_type</td><td>trim_text</td><td>1,564,522</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>buildingUse → building_use</td><td>trim_text</td><td>1,564,522</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>landUse → land_use</td><td>trim_text</td><td>1,564,425</td><td>97</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>buyerGbn → buyer_type</td><td>trim_text</td><td>153,982</td><td>1,410,540</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>slerGbn → seller_type</td><td>trim_text</td><td>153,982</td><td>1,410,540</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>dealingGbn → dealing_type</td><td>trim_text</td><td>305,105</td><td>1,259,417</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>shareDealingType → share_dealing</td><td>trim_text</td><td>169,058</td><td>1,395,464</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>estateAgentSggNm → agent_sgg_name</td><td>trim_text</td><td>143,464</td><td>1,421,058</td><td>204</td><td>0.14%</td><td>0</td></tr>
<tr><td>cdealType → cancel_type</td><td>trim_text</td><td>42,153</td><td>1,522,369</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>cdealDay → cancel_date</td><td>date_iso</td><td>42,153</td><td>1,522,369</td><td>42,153</td><td>100.0%</td><td>0</td></tr>
</table>
- CS-05-R22 해제된 거래(cdealType = O) → 보류 파일로 분리(성립하지 않은 거래) (영향 42,153 · 보류 42,153)
- CS-05-R23 완전히 같은 행 233,223행 → 지우지 않고 same_row_group·same_row_count 로 표시(대리키 trade_seq) (영향 0 · 보류 0)
### 6. SP-01 부동산원 상권 구획도
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>sec_seq → sec_seq</td><td>number</td><td>368</td><td>0</td><td>368</td><td>100.0%</td><td>0</td></tr>
<tr><td>sec_nm → sec_nm</td><td>trim_text</td><td>368</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>sec_nm → sec_nm_norm</td><td>name_norm</td><td>368</td><td>0</td><td>3</td><td>0.82%</td><td>0</td></tr>
<tr><td>year → year</td><td>year_int</td><td>368</td><td>0</td><td>368</td><td>100.0%</td><td>0</td></tr>
</table>
- SP-01-R05 좌표계 EPSG:3857(웹 메르카토르) → coord_wgs84 (영향 0 · 보류 0)
- SP-01-R06 한 칸에 여러 값(쉼표) 260개 상권 → split_multi (영향 0 · 보류 0)
### 7. ST-01 소진공 상가(상권)정보
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>상가업소번호 → store_id</td><td>code_string</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>상호명 → name</td><td>trim_text</td><td>2,772,484</td><td>0</td><td>58</td><td>0.0%</td><td>0</td></tr>
<tr><td>지점명 → branch</td><td>trim_text</td><td>256,730</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>상권업종대분류명 → cat_l_name</td><td>trim_text</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>상권업종중분류명 → cat_m_name</td><td>trim_text</td><td>2,772,484</td><td>0</td><td>151,988</td><td>5.48%</td><td>0</td></tr>
<tr><td>상권업종소분류명 → cat_s_name</td><td>trim_text</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>표준산업분류명 → ksic_name</td><td>trim_text</td><td>2,771,612</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>시도명 → sido_name</td><td>trim_text</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>시군구명 → sgg_name</td><td>trim_text</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>행정동명 → adm_dong_name</td><td>trim_text</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>법정동명 → legal_dong_name</td><td>trim_text</td><td>2,770,555</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>지번주소 → jibun_addr</td><td>trim_text</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>도로명주소 → road_addr</td><td>trim_text</td><td>2,772,484</td><td>0</td><td>20</td><td>0.0%</td><td>0</td></tr>
<tr><td>건물명 → building_name</td><td>trim_text</td><td>992,741</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>층정보 → floor</td><td>trim_text</td><td>1,395,376</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>상호명 → name_norm</td><td>name_norm</td><td>2,772,484</td><td>0</td><td>78,929</td><td>2.85%</td><td>0</td></tr>
<tr><td>상권업종대분류코드 → cat_l_code</td><td>code_string</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>상권업종중분류코드 → cat_m_code</td><td>code_string</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>상권업종소분류코드 → cat_s_code</td><td>code_string</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>상권업종소분류코드 → user_category</td><td>category_map</td><td>2,772,484</td><td>0</td><td>2,266,810</td><td>81.76%</td><td>0</td></tr>
<tr><td>표준산업분류코드 → ksic_code</td><td>code_string</td><td>2,771,612</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>시도코드 → sido_code</td><td>code_string</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>시군구코드 → sgg_code</td><td>code_string</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>행정동코드 → adm_dong_code</td><td>code_string</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>법정동코드 → area_code</td><td>code_string</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>건물관리번호 → building_mgmt_no</td><td>code_string</td><td>2,759,683</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>신우편번호 → zipcode</td><td>code_string</td><td>2,772,484</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>경도 + 위도 → lat, lng</td><td>coord_wgs84</td><td>2,772,484</td><td>0</td><td>2,772,484</td><td>100.0%</td><td>0</td></tr>
</table>
- ST-01-R29 상가업소번호가 비었거나 겹침 → hold_missing_key / dedupe (영향 0 · 보류 0)
- ST-01-R30 동정보·호정보는 전부 빈 값, 나머지는 주소·코드 컬럼에 이미 들어 있는 조각 정보 → 정제본에서 뺌 (원본에는 그대로 있음) (영향 12 · 보류 0)
### 8. ST-02 상권업종 코드표
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>대분류코드 → cat_l_code</td><td>code_string</td><td>247</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>중분류코드 → cat_m_code</td><td>code_string</td><td>247</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>소분류코드 → cat_s_code</td><td>code_string</td><td>247</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>대분류명 → cat_l_name</td><td>trim_text</td><td>247</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>중분류명 → cat_m_name</td><td>trim_text</td><td>247</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>소분류명 → cat_s_name</td><td>trim_text</td><td>247</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>소분류코드 → user_category</td><td>category_map</td><td>247</td><td>0</td><td>168</td><td>68.02%</td><td>0</td></tr>
</table>
- ST-02-R01 인코딩 CP949 → UTF-8(BOM) 로 다시 저장 (영향 0 · 보류 0)
### 9. ST-03 휴게음식점 인허가 — 전국 전체 이력
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>MNG_NO → license_id</td><td>code_string</td><td>649,708</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>BPLC_NM → name</td><td>trim_text</td><td>649,708</td><td>0</td><td>358</td><td>0.06%</td><td>0</td></tr>
<tr><td>BZSTAT_SE_NM → business_type</td><td>trim_text</td><td>649,691</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>SALS_STTS_NM → status</td><td>trim_text</td><td>649,708</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>DTL_SALS_STTS_NM → status_detail</td><td>trim_text</td><td>649,708</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>ROAD_NM_ADDR → road_addr</td><td>trim_text</td><td>503,200</td><td>0</td><td>1,846</td><td>0.37%</td><td>0</td></tr>
<tr><td>LOTNO_ADDR → jibun_addr</td><td>trim_text</td><td>647,888</td><td>0</td><td>1,538</td><td>0.24%</td><td>0</td></tr>
<tr><td>BPLC_NM → name_norm</td><td>name_norm</td><td>649,708</td><td>0</td><td>243,797</td><td>37.52%</td><td>0</td></tr>
<tr><td>LCPMT_YMD → license_date</td><td>date_iso</td><td>649,708</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>CLSBIZ_YMD → close_date</td><td>date_iso</td><td>450,488</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>OPN_ATMY_GRP_CD → opn_atmy_code</td><td>code_string</td><td>649,708</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>LOTNO_ADDR(없으면 ROAD_NM_ADDR) → area_code</td><td>area_code_addr</td><td>649,708</td><td>0</td><td>649,675</td><td>99.99%</td><td>33</td></tr>
<tr><td>LCTN_AREA → area_m2</td><td>number</td><td>601,036</td><td>0</td><td>296,045</td><td>49.26%</td><td>0</td></tr>
<tr><td>CRD_INFO_X + CRD_INFO_Y → lat, lng</td><td>coord_wgs84</td><td>615,422</td><td>0</td><td>615,422</td><td>100.0%</td><td>0</td></tr>
<tr><td>LAST_MDFCN_PNT → last_modified</td><td>datetime_iso</td><td>649,708</td><td>0</td><td>649,708</td><td>100.0%</td><td>0</td></tr>
</table>
- ST-03-R16 영업 중과 폐업 이력이 섞임 → is_open 컬럼 추가(영업/정상=1) — 행은 지우지 않음, 경쟁 점포 수에는 is_open=1 만 (영향 0 · 보류 0)
### 10. ST-04 휴게·일반음식점 인허가 — 2026-06-30 영업 중(통합)
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>관리번호 → license_id</td><td>code_string</td><td>821,775</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>사업장명 → name</td><td>trim_text</td><td>821,775</td><td>0</td><td>291</td><td>0.04%</td><td>0</td></tr>
<tr><td>업태구분명 → business_type</td><td>trim_text</td><td>821,721</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>영업상태명 → status</td><td>trim_text</td><td>821,775</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>상세영업상태명 → status_detail</td><td>trim_text</td><td>821,775</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>도로명주소 → road_addr</td><td>trim_text</td><td>814,847</td><td>0</td><td>2,669</td><td>0.33%</td><td>0</td></tr>
<tr><td>지번주소 → jibun_addr</td><td>trim_text</td><td>820,256</td><td>0</td><td>1,094</td><td>0.13%</td><td>0</td></tr>
<tr><td>사업장명 → name_norm</td><td>name_norm</td><td>821,775</td><td>0</td><td>292,121</td><td>35.55%</td><td>0</td></tr>
<tr><td>인허가일자 → license_date</td><td>date_iso</td><td>821,775</td><td>0</td><td>1</td><td>0.0%</td><td>1</td></tr>
<tr><td>폐업일자 → close_date</td><td>date_iso</td><td>0</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>개방자치단체코드 → opn_atmy_code</td><td>code_string</td><td>821,775</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>지번주소(없으면 도로명주소) → area_code</td><td>area_code_addr</td><td>821,775</td><td>0</td><td>821,763</td><td>100.0%</td><td>12</td></tr>
<tr><td>소재지면적 → area_m2</td><td>number</td><td>817,093</td><td>0</td><td>333,618</td><td>40.83%</td><td>0</td></tr>
<tr><td>좌표정보X + 좌표정보Y → lat, lng</td><td>coord_wgs84</td><td>795,396</td><td>0</td><td>795,396</td><td>100.0%</td><td>0</td></tr>
<tr><td>최종수정시점 → last_modified</td><td>datetime_iso</td><td>821,775</td><td>0</td><td>821,775</td><td>100.0%</td><td>0</td></tr>
</table>
- ST-04-R16 휴게·일반음식점이 두 파일로 나뉨 → split 반대 (영향 0 · 보류 0)
- ST-04-R17 같은 종류 안에서 관리번호(license_id) 중복 → dedupe_latest (영향 988 · 보류 988)
### 11. ST-05 서울 상권분석서비스 점포-행정동
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>기준_년분기_코드 → quarter</td><td>quarter_iso</td><td>211,832</td><td>0</td><td>211,832</td><td>100.0%</td><td>0</td></tr>
<tr><td>행정동_코드 → adm_dong_code</td><td>code_string</td><td>211,832</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>서비스_업종_코드 → service_code</td><td>code_string</td><td>211,832</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>행정동_코드_명 → adm_dong_name</td><td>trim_text</td><td>211,832</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>서비스_업종_코드_명 → service_name</td><td>trim_text</td><td>211,832</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>전체_점포_수 → store_cnt</td><td>number</td><td>211,832</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>일반_점포_수 → general_store_cnt</td><td>number</td><td>211,832</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>프랜차이즈_점포_수 → franchise_store_cnt</td><td>number</td><td>211,832</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>개업_점포_수 → open_store_cnt</td><td>number</td><td>211,832</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>폐업_점포_수 → close_store_cnt</td><td>number</td><td>211,832</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>개업_율 → open_rate_pct</td><td>number</td><td>211,832</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>폐업_률 → close_rate_pct</td><td>number</td><td>211,832</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
</table>
- ST-05-R01 인코딩 CP949 → UTF-8(BOM) 로 다시 저장 (영향 0 · 보류 0)
- ST-05-R14 비율 컬럼 → 값은 그대로 둠 — 지역·업종을 합칠 때는 점포 수로 다시 계산(규칙서에 기록) (영향 0 · 보류 0)
### 12. DM-01 행정동 성별·연령별 주민등록 인구
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>행정기관코드 → adm_code</td><td>code_string</td><td>201,612</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>기준연월 → year_month</td><td>month_iso</td><td>201,612</td><td>0</td><td>201,612</td><td>100.0%</td><td>0</td></tr>
<tr><td>시도명 → sido_name</td><td>trim_text</td><td>201,612</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>시군구명 → sgg_name</td><td>trim_text</td><td>200,292</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>읍면동명 → dong_name</td><td>trim_text</td><td>201,612</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>계 → total</td><td>number</td><td>201,612</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>남자 → male</td><td>number</td><td>201,612</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>여자 → female</td><td>number</td><td>201,612</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
</table>
- DM-01-R09 월마다 컬럼 순서·표기(만0세남자 / 0세남자) 다름 222개 → 정규식 ^(만)?(\d+)세(이상)?(남자|여자)$ → age_NNN_sex 로 통일 (영향 0 · 보류 0)
### 13. DM-02 SGIS 사업체·종사자(읍면동)
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>adm_cd → stat_dong_code</td><td>code_string</td><td>3,554</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>adm_nm → dong_name</td><td>trim_text</td><td>3,554</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>corp_cnt → corp_cnt</td><td>number</td><td>3,554</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>tot_worker → worker_cnt</td><td>number</td><td>3,554</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>all_corp_cnt → sgg_corp_cnt</td><td>number</td><td>3,554</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>all_worker_cnt → sgg_worker_cnt</td><td>number</td><td>3,554</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
</table>
- DM-02-R07 시군구 합계가 모든 읍면동 행에 반복(한 표에 두 단위) → split (영향 0 · 보류 0)
### 14. DM-03 서울 추정매출-행정동
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>컬럼 1개</td><td>quarter_iso</td><td>376,485</td><td>0</td><td>376,485</td><td>100.0%</td><td>0</td></tr>
<tr><td>컬럼 2개</td><td>code_string</td><td>752,970</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>컬럼 2개</td><td>trim_text</td><td>752,970</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>컬럼 48개</td><td>number</td><td>18,071,280</td><td>0</td><td>18,071,280</td><td>100.0%</td><td>0</td></tr>
<tr><td>컬럼 48개</td><td>non_negative</td><td>18,071,280</td><td>0</td><td>2</td><td>0.0%</td><td>2</td></tr>
</table>
### 15. DM-04 서울 길단위인구-행정동
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>컬럼 1개</td><td>quarter_iso</td><td>9,350</td><td>0</td><td>9,350</td><td>100.0%</td><td>0</td></tr>
<tr><td>컬럼 1개</td><td>code_string</td><td>9,350</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>컬럼 1개</td><td>trim_text</td><td>9,350</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>컬럼 22개</td><td>number</td><td>205,700</td><td>0</td><td>205,700</td><td>100.0%</td><td>0</td></tr>
<tr><td>컬럼 22개</td><td>non_negative</td><td>205,700</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
</table>
### 16. DM-05 서울 역사마스터
<table fit-page-width="true" header-row="true">
<tr><td>원본 → 정제 컬럼</td><td>Skill</td><td>채워진 칸</td><td>공백만→빈 값</td><td>바뀐 칸</td><td>정제율</td><td>보류 칸</td></tr>
<tr><td>BLDN_ID → station_id</td><td>code_string</td><td>784</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>BLDN_NM → name</td><td>trim_text</td><td>784</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>ROUTE → line</td><td>trim_text</td><td>784</td><td>0</td><td>0</td><td>0.0%</td><td>0</td></tr>
<tr><td>BLDN_NM → name_norm</td><td>name_norm</td><td>784</td><td>0</td><td>88</td><td>11.22%</td><td>0</td></tr>
<tr><td>LOT + LAT → lat, lng</td><td>coord_wgs84</td><td>784</td><td>0</td><td>13</td><td>1.66%</td><td>0</td></tr>
</table>
- DM-05-R06 역 이름 하나에 노선별 ID 여러 개(예: 홍대입구 3개) → 기본키 = station_id, name 은 키로 쓰지 않음 (영향 0 · 보류 0)