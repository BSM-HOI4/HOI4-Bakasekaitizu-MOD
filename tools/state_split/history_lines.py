"""Historic borders that the state borders should be able to show (used by split_history.py).

LINES:  name -> (priority, 'lon,lat lon,lat ...')  real coordinates, drawn as a barrier; higher priority wins when pieces get too small
UNITS:  name -> (priority, {country in Natural Earth admin-1: [[units of group 1], [units of group 2] ...]})  units not named form one more group;
Borders of today's countries are barriers of priority 5 by themselves.
"""
LINES = {
    # ---- Korea, Vietnam
    '38度線': (9, '124.0,38.0 129.5,38.0'),
    'ベトナム17度線': (9, '106.4,17.0 107.6,17.0'),
    'ベトナム16度線': (6, '107.0,16.0 108.5,16.0'),
    # ---- Poland: 1914 (partitions as of 1815), 1795, 1921-39, 1939
    '独露国境1914': (8, '21.05,55.92 21.4,55.75 21.6,55.4 22.0,55.12 22.6,55.05 22.85,54.9 22.72,54.6 22.75,54.35 22.7,54.1 22.6,53.85 22.4,53.72 22.0,53.52 21.6,53.47 21.2,53.38 '
                   '20.6,53.2 20.3,53.2 19.75,53.15 19.5,53.17 19.3,53.15 19.05,53.09 18.65,52.95 18.4,52.7 18.35,52.5 17.85,52.35 17.85,52.1 17.95,51.85 18.05,51.6 18.08,51.4 '
                   '18.1,51.25 18.4,51.1 18.65,50.85 18.85,50.7 19.0,50.5 19.08,50.35 19.09,50.22'),
    '墺露国境1914': (8, '19.09,50.22 19.6,50.23 19.95,50.17 20.4,50.1 20.7,50.2 21.2,50.4 21.72,50.63 22.0,50.6 22.6,50.48 23.0,50.3 23.5,50.32 24.0,50.45 24.6,50.4 25.1,50.2 25.3,50.0 '
                   '25.9,49.85 26.2,49.6 26.2,49.0 26.4,48.55'),
    'ポーランド立憲王国の東': (7, '24.05,50.6 24.0,50.9 23.65,51.5 23.65,52.1 23.0,52.35 22.5,52.55 22.4,52.75 22.6,52.95 22.85,53.2 22.6,53.5 23.3,53.75 23.85,53.9 24.0,54.4 23.9,54.9 23.0,55.07'),
    '第三次分割1795': (6, '19.2,50.35 19.8,50.65 20.0,51.0 19.9,51.4 20.3,51.6 21.2,51.87 21.1,52.15 21.6,52.4 21.9,52.6 22.6,52.4 23.3,52.3 23.4,52.45 23.9,53.0 23.9,53.6 24.0,54.2'),
    '第一次分割1772の露': (6, '27.6,55.8 28.8,55.5 29.5,55.1 29.9,54.9 29.9,54.5 30.0,53.7 30.1,53.0 30.3,52.4 31.5,52.1'),
    'ドイツ・ポーランド国境1922': (9, '18.07,54.85 17.9,54.6 17.7,54.3 17.4,54.0 17.42,53.75 17.25,53.5 16.95,53.2 16.6,53.07 16.2,52.87 15.88,52.7 15.8,52.4 16.0,52.1 16.2,51.9 16.45,51.82 16.7,51.65 '
                        '17.1,51.58 17.55,51.5 17.85,51.4 17.85,51.2 18.1,51.12 18.35,51.1 18.45,50.95 18.55,50.7 18.75,50.5 18.93,50.42 18.93,50.28 18.8,50.2 18.4,50.12 18.35,49.93'),
    '東プロイセン南1920': (9, '18.8,53.97 18.85,53.8 19.0,53.62 19.35,53.55 19.7,53.45 19.85,53.3 20.1,53.36 20.35,53.27 20.6,53.2 21.2,53.38'),
    'ダンツィヒ': (6, '18.56,54.46 18.36,54.28 18.45,54.1 18.65,54.0 18.8,53.97 18.93,54.0 19.05,54.05 19.3,54.2 19.35,54.28 19.6,54.45'),
    'リガ条約1921': (9, '28.0,55.85 28.0,55.4 27.8,55.15 27.75,54.85 27.4,54.6 27.35,54.2 27.0,53.9 26.95,53.4 26.95,53.1 27.1,52.8 27.3,52.5 27.6,52.3 27.6,52.05 27.6,51.6 27.35,51.4 27.35,51.1 27.3,50.8 27.25,50.55 '
                  '26.75,50.3 26.4,50.05 26.2,49.6 26.2,49.0 26.4,48.55'),
    '独ソ1939ビャウィストク': (7, '22.9,53.95 22.4,53.72 21.95,53.45 21.7,53.15 22.0,52.75 22.4,52.62 22.7,52.4 23.2,52.25'),
    '総督府の西': (7, '22.2,52.62 21.6,52.55 21.1,52.5 20.65,52.4 20.1,52.35 20.1,51.95 19.75,51.7 19.55,51.4 19.2,51.0 18.95,50.87 19.3,50.62 19.62,50.45 19.65,50.1 19.55,49.85 19.4,49.55'),
    'ヴィリニュス地方1920': (8, '26.6,55.68 26.1,55.35 25.7,55.05 25.0,54.95 24.7,54.7 24.4,54.35 23.9,54.05 23.5,53.95'),
    'メーメル': (6, '22.6,55.07 22.0,55.07 21.6,55.2 21.25,55.3'),
    # ---- 1917-18, 1914-18
    '東部戦線1917': (5, '24.0,56.95 24.6,56.75 25.4,56.5 26.4,55.95 26.6,55.5 26.6,54.6 26.0,53.7 26.0,53.1 26.1,52.1 25.6,51.4 25.3,50.75 25.3,50.0 25.4,49.4 25.5,48.8'),
    '西部戦線': (8, '2.7,51.17 2.85,50.85 2.83,50.43 2.85,50.28 2.88,49.93 3.0,49.58 3.35,49.42 4.05,49.3 4.6,49.2 5.35,49.25 5.55,48.92 6.05,48.9 6.6,48.65 7.0,48.15 7.05,47.45'),
    # ---- France, Germany
    '占領地域境界線1940': (8, '-1.0,43.1 -0.6,43.8 -0.35,44.5 0.1,45.1 0.35,45.7 0.45,46.3 0.7,47.2 1.4,47.3 2.2,47.15 2.9,46.8 3.4,46.6 4.1,46.45 4.9,46.75 5.4,47.0 5.9,46.6 6.1,46.3'),
    'ライン左岸': (7, '8.2,48.97 8.45,49.45 8.3,49.98 7.75,50.1 7.6,50.35 7.0,50.9 6.75,51.25 6.6,51.6 6.1,51.86'),
    '米仏占領地域1945': (6, '7.8,48.97 8.6,48.8 9.0,48.62 9.5,48.55 10.0,48.35 10.1,48.0'),
    '北シュレースヴィヒ': (8, '8.5,55.35 9.0,55.42 9.6,55.47'),
    # ---- Finland, Baltic
    'カレリア1939': (9, '29.9,60.1 30.1,60.3 30.4,60.5 30.7,60.65 31.2,60.75 31.9,61.05 32.3,61.4 32.7,61.75 32.1,62.2 31.6,62.75 31.5,63.0'),
    'サッラ1939': (7, '29.7,66.3 30.1,66.7 29.9,67.0 29.4,67.4 29.0,67.75'),
    'ペツァモ1939': (8, '28.45,68.45 29.0,68.85 30.1,69.3 31.2,69.55 32.0,69.8 32.6,69.9'),
    # ---- Czechoslovakia, Hungary, Romania, Yugoslavia
    'ズデーテン1938西': (8, '12.9,49.25 13.3,49.2 13.7,49.0 14.2,48.75 14.6,48.7'),
    'ズデーテン1938北': (8, '12.9,49.25 12.95,49.65 13.1,49.95 13.5,50.2 13.9,50.45 14.4,50.55 14.85,50.65 15.3,50.6 15.8,50.5 16.2,50.25 16.4,49.9 16.9,49.75 17.3,49.65 17.8,49.7 18.0,49.75 18.3,49.9'),
    'ズデーテン1938南': (7, '15.3,48.95 15.9,48.95 16.5,48.93 16.85,48.85'),
    '第一次ウィーン裁定': (8, '17.3,48.05 17.8,48.2 18.3,48.15 18.8,48.2 19.3,48.25 19.9,48.4 20.4,48.65 21.0,48.72 21.3,48.65 21.8,48.55 22.3,48.45 22.8,48.3 23.2,48.1'),
    '第二次ウィーン裁定': (9, '21.8,47.0 22.4,46.95 22.9,46.85 23.4,46.7 23.9,46.75 24.3,46.65 24.5,46.35 24.8,46.05 25.2,45.9 25.7,45.75 26.0,45.85 26.3,45.95'),
    'トランスニストリア総督府': (7, '27.8,48.45 28.2,48.65 28.7,48.6 29.3,48.4 30.0,48.15 30.9,48.05 31.3,47.6 31.9,47.1 32.0,46.6'),
    'スロベニアの独伊境界': (6, '13.7,46.3 14.2,46.1 14.6,46.08 15.1,45.95 15.6,45.8'),
    'マケドニアの勃アルバニア境界': (6, '21.4,42.25 21.1,41.9 20.95,41.5 20.75,41.2'),
    # ---- Italy
    '南チロル': (7, '10.5,46.45 10.9,46.35 11.2,46.25 11.5,46.35 11.9,46.55'),
    # ---- Turkey, Middle East, Iran
    'セーヴル条約のスミルナ': (7, '26.7,39.3 27.4,39.3 28.0,39.0 28.3,38.6 28.2,38.1 27.7,37.85 27.2,37.75'),
    'ウィルソンのアルメニア': (7, '38.3,41.0 38.6,40.5 39.3,39.9 40.0,39.3 40.8,38.9 41.5,38.5 42.2,38.2 43.0,37.9 44.3,37.85'),
    'イラン英露協商1907の露': (7, '45.6,34.5 48.5,33.6 51.7,32.6 54.4,31.9 58.6,34.4 61.2,35.6'),
    'イラン英露協商1907の英': (7, '60.8,33.0 59.2,32.9 57.1,30.3 56.3,27.1'),
    'パレスチナ分割案の南': (6, '34.3,31.3 34.8,31.3 35.4,31.3'),
    # ---- Russia, Manchuria, China
    '樺太50度線': (9, '141.8,50.0 144.0,50.0'),
    '千島1855': (7, '148.7,45.4 149.4,45.75'),
    '外満洲アイグン': (8, '119.9,53.4 121.5,54.8 124.0,55.7 127.0,55.6 130.0,55.6 132.5,54.8 135.0,54.6'),
    '満洲国の西と熱河': (9, '119.85,39.95 119.2,40.25 118.4,40.35 117.6,40.6 116.9,40.75 116.6,41.3 116.1,41.9 116.0,42.4 117.0,43.0 118.0,43.8 118.9,44.8 119.3,46.0 119.0,46.7'),
    '蒙古聯合自治政府の南': (8, '106.8,40.3 108.0,40.6 109.5,40.3 110.4,39.7 111.3,39.45 112.3,39.2 113.2,39.1 114.0,39.5 114.8,40.0 115.6,40.4 116.3,40.75'),
    '関東州': (6, '121.2,39.35 121.7,39.4 122.3,39.55'),
    '日中戦線1941': (6, '111.0,39.45 110.6,38.0 110.4,36.5 110.3,34.7 111.5,35.0 113.4,34.9 114.3,34.75 115.2,33.5 114.3,32.3 113.5,31.7 111.8,31.4 111.2,30.7 112.3,29.9 113.2,29.3 113.9,28.95 115.2,29.05 115.8,28.5 '
                     '116.3,28.6 117.5,29.7 118.7,29.9 119.8,29.9 120.5,29.7 121.6,29.5'),
    '西康': (7, '102.2,33.0 102.1,31.5 102.2,30.2 102.5,29.0 102.0,28.0 101.6,27.6'),
    # ---- Africa
    'スペイン領モロッコ': (8, '-6.25,35.05 -5.5,34.95 -4.8,34.9 -4.0,34.95 -3.3,34.95 -2.4,35.05'),
    'アオゾウ地帯': (7, '15.9,23.0 15.99,22.0 18.0,20.8 20.0,19.8 24.0,18.7'),
    'ドイツ領ニューギニア': (7, '141.0,-5.1 143.5,-5.8 146.0,-7.3 148.0,-8.05'),
    # ---- North America
    '連合国アリゾナ準州': (7, '-109.05,34.0 -103.0,34.0'),
}

UNITS = {
    'ドイツ占領地域と東西': (9, {'Germany': [['Brandenburg', 'Mecklenburg-Vorpommern', 'Sachsen', 'Sachsen-Anhalt', 'Thüringen'], ['Berlin'], ['Saarland'],
                                  ['Schleswig-Holstein', 'Hamburg', 'Niedersachsen', 'Nordrhein-Westfalen'], ['Bayern', 'Hessen', 'Bremen'], ['Rheinland-Pfalz']]}),
    'オーデル・ナイセの東': (7, {'Poland': [['West Pomeranian', 'Lubusz', 'Lower Silesian', 'Opole'], ['Warmian-Masurian']]}),
    'アルザス・ロレーヌ、サヴォワ、ニース': (8, {'France': [['Bas-Rhin', 'Haute-Rhin', 'Moselle'], ['Savoie', 'Haute-Savoie'], ['Alpes-Maritimes'], ['Haute-Corse', 'Corse-du-Sud']]}),
    'イタリア統一と未回収地': (7, {'Italy': [['Bozen', 'Trento'], ['Trieste', 'Gorizia'], ['Parma', 'Piacenza'], ['Modena', 'Reggio Emilia']]}),
    'チェコの諸邦': (6, {'Czech Republic': [['Jihomoravský', 'Olomoucký', 'Zlínský', 'Moravskoslezský']]}),
    'ウクライナ西部とクリミア': (8, {'Ukraine': [['Transcarpathia'], ["L'viv", "Ivano-Frankivs'k", "Ternopil'"], ['Volyn', 'Rivne'], ['Chernivtsi']]}),
    'クリミア・ドンバス': (7, {'Ukraine': [["Donets'k", "Luhans'k"]], 'Russia': [['Crimea', 'Sevastopol'], ['Kaliningrad'], ['Tuva'], ['Chechnya', 'Ingush'], ['Sakhalin'], ['Adygey', 'Krasnodar']]}),
    'ルーマニア': (9, {'Romania': [['Satu Mare', 'Arad', 'Bihor', 'Maramures', 'Cluj', 'Bistrita-Nasaud', 'Salaj', 'Hunedoara', 'Covasna', 'Brasov', 'Sibiu', 'Mures', 'Harghita', 'Alba', 'Timis', 'Caras-Severin'],
                                ['Suceava'], ['Constanta', 'Tulcea'], ['Botosani', 'Iasi', 'Vaslui', 'Galati', 'Neamt', 'Bacau', 'Vrancea']]}),
    'ルーマニアのバナトとオルテニア': (6, {'Romania': [['Timis', 'Caras-Severin'], ['Mehedinti', 'Dolj', 'Olt', 'Gorj', 'Vâlcea']], 'Bulgaria': [['Dobrich', 'Silistra']]}),
    'ユーゴスラビア': (8, {'Croatia': [['Istarska'], ['Zadarska', 'Šibensko-Kninska', 'Splitsko-Dalmatinska', 'Dubrovacko-Neretvanska']],
                          'Republic of Serbia': [['Južno-Backi', 'Severno-Backi', 'Zapadno-Backi'], ['Južno-Banatski', 'Severno-Banatski', 'Srednje-Banatski'], ['Sremski']]}),
    'ギリシャの拡大': (7, {'Greece': [['Anatoliki Makedonia kai Thraki'], ['Dytiki Makedonia', 'Kentriki Makedonia'], ['Thessalia'], ['Ipeiros'], ['Kriti'], ['Notio Aigaio'], ['Ionioi Nisoi'], ['Voreio Aigaio']]}),
    'トルコ': (8, {'Turkey': [['Hatay'], ['Kars', 'Ardahan', 'Iğdir', 'Artvin'], ['Edirne', 'Kirklareli', 'Tekirdag']]}),
    'シリア委任統治': (6, {'Syria': [['Lattakia', 'Tartus'], ["As Suwayda'"], ['Dayr Az Zawr', 'Hasaka (Al Haksa)', 'Ar Raqqah'], ['Aleppo', 'Idlib']]}),
    'イラクのクルディスタン': (6, {'Iraq': [['Dihok', 'Arbil', 'As-Sulaymaniyah'], ['Ninawa']]}),
    'イランの自治政府': (6, {'Iran': [['East Azarbaijan', 'Ardebil', 'West Azarbaijan'], ['Khuzestan']]}),
    'コーカサス': (7, {'Georgia': [['Abkhazia'], ['Ajaria']]}),
    '南北戦争': (9, {'United States of America': [['Virginia', 'North Carolina', 'South Carolina', 'Georgia', 'Florida', 'Alabama', 'Mississippi', 'Louisiana', 'Texas', 'Arkansas', 'Tennessee'],
                                  ['Kentucky'], ['Missouri'], ['West Virginia'], ['Maryland', 'Delaware', 'District of Columbia'], ['Oklahoma'], ['Kansas'], ['New Mexico', 'Arizona']]}),
    '連合国の各州': (8, {'United States of America': [[s] for s in ('Virginia', 'North Carolina', 'South Carolina', 'Georgia', 'Florida', 'Alabama', 'Mississippi', 'Louisiana', 'Texas', 'Arkansas', 'Tennessee')]}),
    'メキシコ割譲とルイジアナ買収': (7, {'United States of America': [['California', 'Nevada', 'Utah', 'Arizona'], ['Washington', 'Oregon', 'Idaho'], ['Texas'],
                                                ['Montana', 'Wyoming', 'North Dakota', 'South Dakota', 'Nebraska', 'Kansas', 'Iowa', 'Missouri', 'Arkansas', 'Louisiana', 'Oklahoma', 'Colorado', 'Minnesota']]}),
    'スペイン内戦1936': (8, {'Spain': [['Gerona', 'Barcelona', 'Lérida', 'Tarragona', 'Castellón', 'Valencia', 'Alicante', 'Murcia', 'Albacete', 'Cuenca', 'Guadalajara', 'Madrid', 'Toledo', 'Ciudad Real', 'Badajoz', 'Jaén', 'Almería', 'Málaga'],
                                    ['Asturias', 'Cantabria', 'Bizkaia', 'Gipuzkoa']]}),
    'アイルランドと英国': (8, {'United Kingdom': 'geonunit'}),
    'ベトナム三圻': (7, {'Vietnam': [['Hồ Chí Minh city', 'Bà Rịa - Vũng Tàu', 'Đông Nam Bộ', 'Bình Dương', 'Bình Phước', 'Tây Ninh', 'Long An', 'Tiền Giang', 'Bến Tre', 'Trà Vinh', 'Vĩnh Long', 'Ðong Tháp', 'An Giang',
                                          'Kiên Giang', 'Can Tho', 'Hau Giang', 'Sóc Trăng', 'Bạc Liêu', 'Cà Mau'],
                                         ['Thanh Hóa', 'Nghệ An', 'Ha Tinh', 'Quảng Bình', 'Quảng Trị', 'Thừa Thiên - Huế', 'Đà Nẵng', 'Quàng Nam', 'Quảng Ngãi', 'Bình Định', 'Phú Yên', 'Khánh Hòa', 'Ninh Thuận', 'Bình Thuận',
                                          'Kon Tum', 'Gia Lai', 'Đắk Lắk', 'Đắk Nông', 'Lâm Đồng']]}),
    'タイの失地': (7, {'Cambodia': [['Batdâmbâng', 'Bântéay Méanchey', 'Siemréab', 'Krong Pailin', 'Otdar Mean Chey']], 'Malaysia': [['Kedah', 'Perlis'], ['Kelantan', 'Terengganu'], ['Sabah'], ['Sarawak']],
                      'Laos': [['Xaignabouri']]}),
    'パキスタンとインドの分割': (7, {'Pakistan': [['Baluchistan'], ['Sind'], ['Punjab'], ['K.P.', 'F.A.T.A.', 'Khyber Pakhtunkhwa', 'Federally Administered Tribal Areas']], 'India': [['Punjab', 'Haryana', 'Himachal Pradesh', 'Chandigarh'], ['West Bengal'], ['Jammu and Kashmir', 'Ladakh'], ['Goa']]}),
    'アフリカの分離独立と委任統治': (7, {'Nigeria': [['Abia', 'Anambra', 'Akwa Ibom', 'Cross River', 'Ebonyi', 'Enugu', 'Imo', 'Rivers', 'Bayelsa']], 'Cameroon': [['Nord-Ouest', 'Sud-Ouest']], 'Ghana': [['Volta']],
                                 'Democratic Republic of the Congo': [['Katanga']], 'Ethiopia': [['Somali'], ['Tigray']],
                                 'South Africa': [['Free State'], ['KwaZulu-Natal'], ['Gauteng', 'Limpopo', 'Mpumalanga', 'North West']], 'Libya': [['Al Butnan', 'Al Qubbah', 'Al Jabal al Akhdar', 'Al Marj', 'Benghazi', 'Ajdabiya', 'Al Kufrah'], ["Ash Shati'", 'Sabha', 'Murzuq', 'Wadi al Hayaa', 'Ghat', 'Al Jufrah']], 'Egypt': [["Janub Sina'", "Shamal Sina'"]],
                                 'Angola': [['Cabinda']]}),
    '中国の省': (7, {'China': [['Xizang'], ['Xinjiang'], ['Qinghai'], ['Liaoning', 'Jilin', 'Heilongjiang'], ['Guangxi', 'Guangdong'], ['Yunnan'], ['Hainan']]}),
}
