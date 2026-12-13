# El Salvador 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for sv in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc sv --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc sv --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/sv_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 0 procedural (evidence only), 2 need reading, 0 confirmed (0 automatically). 35 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Needs reading (no box: write the values first)

- `sv-E5261F06-1942-4820-8452-F6B208A8D13C` 2021-10-20 LEGISLACION DICTAMEN #15 DESFAVORABLE: a la iniciativa de varios diputados, en el sentido se adicione un artíc [other]: The kind of vote could not be read from its wording ('LEGISLACION DICTAMEN #15 DESFAVORABLE: a la iniciativa de varios diputados, en el sentido se adicione un artículo 133-A '): read the question put, then write yea/nay.
- `sv-623A81E2-E843-4E78-A962-81D4F3E89CA5` 2021-03-25 COMISION DE LA FAMILIA DICTAMEN #13 ARCHIVO: Por haber perdido actualidad a la fecha y por haberse resuelto el [other]: The kind of vote could not be read from its wording ('COMISION DE LA FAMILIA DICTAMEN #13 ARCHIVO: Por haber perdido actualidad a la fecha y por haberse resuelto el fondo de '): read the question put, then write yea/nay.

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `sv-A726EFCD-9B04-41D1-A928-078424E895CF` 2026-11-10 COMISION DE SALVADOREÑOS EN EL EXTERIOR, LEGISLACION Y GOB. DICTAMEN #85 FAVORABLE: a la iniciativa del presid
- `sv-83EE52D5-F42C-4B37-9886-77114EA1216E` 2026-11-10 COMISION DE SALVADOREÑOS EN EL EXTERIOR, LEGISLACION Y GOB. DICTAMEN #84 FAVORABLE: a la iniciativa del presid
- `sv-34ACD6CB-9C7B-48A9-8A68-43D4635891C3` 2026-08-14 COMISION DE SALVADOREÑOS EN EL EXTERIOR, LEGISLACION Y GOBIERNO DICTAMEN #75 FAVORABLE: a la iniciativa del pr
- `sv-028B4C53-8D42-4D81-93A5-FCB161430083` 2026-08-14 COMISION DE SALVADOREÑOS EN EL EXTERIOR, LEGISLACION Y GOBIERNO DICTAMEN #74 FAVORABLE: a la iniciativa del pr
- `sv-D85C342E-AB6A-4A8B-841C-B58CFEDE413C` 2026-07-22 COMISION DE SALVADOREÑOS EN EL EXTERIOR LEGISLACION Y GOB DICTAMEN #72 FAVORABLE: a la iniciativa del presiden
- `sv-85F4BF17-4ECD-4B0B-80BC-4A7D1A030355` 2026-03-17 COMISION DE SALVADOREÑOS EN EL EXTERIOR LEGISLACION Y GOBIERNO DICTAMEN #60 FAVORABL: a la iniciativa del pres
- `sv-29B8C15D-EAD1-48B7-AEB7-1C45A9C674FF` 2025-08-07 COMISION DE SALVADOREÑOS EN EL EXTERIOR LEGISLACION Y GOBIERNO DICTAMEN #43 FAVORABLE: a la iniciativa del pre
- `sv-5D7E3577-8DA9-47FC-8D77-8B121E0B32FE` 2024-11-05 COMISION DE SALVADOREÑOS EN EL EXTERIOR DICTAMEN #16 FAVORABLE: a la iniciativa del vicepresidente de la Repúb
- `sv-D62B66F7-2D18-46D3-83B3-C615DAE81AB9` 2024-10-03 SALVADOREÑOS EN EL EXTERIOR LEGISLACION Y GOBIERNO DICTAMEN #8 FAVORABLE: a la niciativa del presidente de la 
- `sv-08DE29B7-1F49-4F73-8CE6-C2C0F3753FCE` 2024-10-03 SALVADOREÑOS EN EL EXTERIOR LEGISLACION Y GOBIERNO DICTAMEN #9 FAVORABLE: a la iniciativa del presidente de la
- `sv-F6B7FD53-5603-4E47-91CC-38AEF2EAB738` 2024-05-15 PIEZA 2A DT: Iniciativa de diputados del Grupo Parlamentario Nuevas Ideas, en el sentido se exonere al Vicemin
- `sv-EFB57F23-016E-4CAF-8C2C-14141D911C32` 2024-05-15 PIEZA 2A FS: Iniciativa de diputados del Grupo Parlamentario Nuevas Ideas, en el sentido se exonere al Vicemin
- `sv-7CDC2C89-BE2A-403C-9371-57509D9B2B6E` 2023-12-20 PIEZA 2A DT: Iniciativa de diputados del Grupo Parlamentario Nuevas Ideas, en sentido se reforme la “Ley Espec
- `sv-1E1536C5-38D1-464C-A88D-0FC24800CEF5` 2023-12-20 PIEZA 4A DT: Iniciativa del presidente de la República, por medio de la viceministra de Diáspora y Movilidad H
- `sv-137CAD7C-14BA-48BF-8938-D9AFA41B6386` 2023-12-20 PIEZA 2A FS: Iniciativa de diputados del Grupo Parlamentario Nuevas Ideas, en sentido se reforme la “Ley Espec
- `sv-0DE165F8-987A-4A54-B993-73F9FCF513B9` 2023-12-20 PIEZA 4A FS: Iniciativa del presidente de la República, por medio de la viceministra de Diáspora y Movilidad H
- `sv-2FA210A5-9BCA-411D-9B06-5BECAF848F8C` 2023-04-26 CULTURA Y EDUCACION DICTAMEN #39 FAVORABLE.: a la iniciativa del diputado Juan Carlos Mendoza, en el sentido s
- `sv-4A528DC4-5E03-4CD3-AA1C-5670331C046A` 2022-12-14 HACIENDA DICTAMEN #190 FAVORABLE: a la iniciativa del presidente de la República, por medio del ministro de Ju
- `sv-0D28E6F9-DF9D-4534-8462-0A5F9B847801` 2022-06-21 HACIENDA DICTAMEN #146 FAVORABLE: a la iniciativa del presidente de la República, por medio del ministro de Ha
- `sv-61CDA8D5-1927-4A7F-9A63-1A9A80E042C8` 2021-04-15 SALUD DICTAMEN #47 ARCHIVO: a los expedientes número: a) 1678-1-2020-1, que contiene solicitud de diputados de
- `sv-1973811B-48A9-45FD-821A-A35BFD9BE2A8` 2020-12-17 RELACIONES EXTERIORES DICTAMEN #65 FAVORABLE: A la iniciativa del presidente de la República por medio de la m
- `sv-4020BC68-6964-4C8C-93BD-15A1EC72CBD1` 2020-11-12 CULTURA Y EDUCACION DICTAMEN #91 FAVORABLE: que contiene iniciativa del diputado Juan José Martel, en el senti
- `sv-A8DEC2CD-7ED2-40A2-AA5F-35F1CE6D6074` 2020-07-29 SALUD DICTAMEN #31 RECHAZANDO OBSERVACIONES.: a la nota del presidente de la República devolviendo observado e
- `sv-9A0FC19C-B5BE-4509-89E2-7EDF0D9BBC79` 2020-06-04 SALUD DICTAMEN #26 FAVORABLE.: a los expedientes N.° 296-8-2018-1, 466-10-2018-1 y 553-12-2018-1, que por su o
- `sv-E98F7FE6-63EC-4B3B-99A4-DDC813D55846` 2019-12-05 CULTURA Y EDUCACION DICTAMEN #63 FAVORABLE: a la iniciativa de varios diputados, en el sentido se conceda al f
- `sv-9900B3E7-48F8-469C-AA27-08DD604FFA3E` 2019-12-05 CULTURA Y EDUCACION DICTAMEN #63 FAVORABLE: a la iniciativa de varios diputados, en el sentido se conceda al f
- `sv-6BCF5EE3-EEB1-426D-88E6-7CBA9D2AD730` 2019-12-05 CULTURA Y EDUCACION DICTAMEN #64 FAVORABLE: a la iniciativa de varios diputados, en el sentido se conceda al f
- `sv-2F062BD9-EE15-4C77-8FB5-6F1180828875` 2019-12-05 CULTURA Y EDUCACION DICTAMEN #65 FAVORABLE.: a la iniciativa de varios diputados, en el sentido se conceda al 
- `sv-DBCB1280-22AA-40F6-A0A3-A464D63B7358` 2019-10-24 CULTURA Y EDUCACION DICTAMEN #59 FAVORABLE: a la iniciativa del diputado Josué Godoy, en el sentido se conceda
- `sv-2A3CEF2A-8E0C-4F6D-908A-349931D766B9` 2019-10-24 CULTURA Y EDUCACION DICTAMEN #56 FAVORABLE.: a la iniciativa de varios diputados, en el sentido se conceda al 
- `sv-E4E534E8-BBCF-4BC0-BF40-B177ED583368` 2019-07-11 CULTURA Y EDUCACION DICTAMEN #35 FAVORABLE: a la iniciativa del diputado Reinaldo Carballo, en el sentido se c
- `sv-5A79E858-462B-4F28-ADA6-47A451362BB7` 2019-05-02 RELACIONES EXTERIORES DICTAMEN No28 ARCHIVO: por haberse resuelto lo solicitado en el Decreto No. 286 del 2 de
- `sv-BA009A52-AF1F-4867-B5A7-899D8C2FE4B8` 2019-04-10 CULTURA Y EDUCACION DICTAMEN #26 FAVORABLE: a la iniciativa de varios diputados, en el sentido se conceda al f
- `sv-A927182A-5D1F-444E-8809-86F7FA1D651D` 2019-04-02 RELACIONES EXTERIORES DICTAMEN No5 FAVORABLE: A la iniciativa del presidente de la República por medio del min
- `sv-5CE44CD7-3C1D-443A-823A-C04E1B24D2D2` 2018-04-26 COMISION DE CULTURA, DICTAMEN No 148 FAVORABLE: A la iniciativa del presidente de la asamblea legislativa dipu

