# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 12.666 Zeilen · APP_VERSION 5.23
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():77 · _reload_lock():84 · _stale_opt():89
- L130 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():132 · _boot_config():145 · _monitor_boot():177
- L185 Tasarım sabitleri
- L233 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():238 · _light_fig():250 · plot():264 · picked_x():276 · table():291 · button():295 · toggle():299 · lmap():326 · H():331
- L340 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():346 · _qp():399 · _pl_v514():423 · _profile_of_session():441 · _profile_load():472 · _save_state():512 · link():607 · _consume():613 · anchor():634 · reorder_merge():641 · apply_move():653 · move_item():674
- L736 Biçim yardımcıları: safe_url():738 · esc():743 · tr():748 · pct():758 · chg():768 · _ext_when():779 · _ext_tip():787 · ext_html():801 · ext_text():817 · ext_row():826 · px_when():838 · pdec():851 · money():861 · big():869 · col():882 · avatar():889 · svg_spark():905 · src_chip():920 · badge():928 · seg():932 · step_head():957
- L963 Stil
- L1872 Grafikler: _layout():1874 · _rangebreaks():1884 · handle_chart_event():1914 · apply_pending_tf():1942 · render_big_chart():1951 · candle_label():1980 · price_chart():1988 · compute_tech():2021 · gauge():2047 · pivots():2062
- L2071 Üst bar + arama: render_search():2099 · theme_vars():2227 · theme_css():2241 · panel():2259 · notes_body():2265 · _notify_save():2297 · notify_settings():2312 · notify_pull():2402 · _pulse_live_impl():2439 · account_body():2452 · render_sidebar():2503 · render_header():2530 · health_panel():2556
- L2573 BÖLÜM: PİYASALAR: range_controls():2575 · period_stats():2590
- L2605 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():2611 · _est_snapshot():2618 · earnings_card():2626 · _ecal_item():2729 · _ecal_slot():2760 · render_earnings_week():2772 · _next_earn_txt():2839 · render_chart_panel():2853 · grade_color():2942 · _grade_cached():2956 · render_tech():2960 · render_sr():3048 · news_link():3081 · news_rows():3090
- L3113 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3115 · list_event():3127 · _wl_set():3138 · watch_list_ui():3147 · render_watchlist_compact():3184 · squarify():3214 · html_treemap():3257 · heat_color():3279 · render_sector_block():3284 · render_sector_map():3302 · _mv_cap_txt():3337 · render_movers():3343 · _macro_fallback():3439 · _macro_section():3457 · _econ_section():3499 · _econ_mp():3522 · _econ_render():3529 · _econ_poll_impl():3546 · render_piyasalar():3570
- L3633 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():3635 · value_bundle():3685 · vp_state():3793 · vp_kwargs():3874 · build_path():3904 · _vg_changed():3917 · _vg_reset():3933 · render_basis():3943 · value_cfg():3975 · _model_kwargs():4082 · fin_bar_chart():4086 · rgba():4104 · _clean():4112 · bar_fig():4116 · line_fig():4147 · eps_proj_fig():4167 · peer_scatter():4197 · fair_path_chart():4238 · quarter_bar_fig():4320 · _src_badge():4346 · render_quarters():4358 · _cell():4463 · _vmark():4481 · render_value():4490 · render_value_head():4527 · _qv():4598
- L4610 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():4621 · quarters_fig():4627 · _fy_tag():4681 · render_fund_quarters():4686 · _quarter_table():4745 · render_analyst_panel():4803
- L4909 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():4940 · _fd_close():4944 · _fd_year_cb():4954 · _fd_cat_cb():4964 · _fd_chg():4970 · fd_fig():4982 · render_fund_drill():5029 · render_value_fundamentals():5179 · _fund_rest():5244 · fmt_count():5288 · _fy_label():5301 · render_revenue_mix():5308
- L5396 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():5401 · _ms():5414 · _rnd():5422 · render_lt_semis():5430 · _si_options():5459 · _si_label():5469 · _si_fmt_sh():5474 · si_data():5482 · render_lt_short():5510 · render_lt_vix():5573 · _quote_box():5587 · render_lt_quote():5595 · render_longterm():5605
- L5669 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():5672 · get_regime():5685 · _flt_reset():5696 · cond_editor():5705 · render_filter_editor():5730
- L5761 kayıtlı filtreler: flt_snapshot():5762 · apply_pending_filter():5769 · render_saved_filters():5789 · _seed_journal():5850 · opp_chart():5863
- L5883 YAPAY ZEKA TRADE FIRSATLARI: _pl():5903 · _plf():5907 · st_overlay():5912 · _bar_date():5994 · render_flow_box():6001 · _sbar():6078 · render_market_pulse():6084 · render_sentiment_box():6157 · _pulse_section():6267 · strat_legend():6277 · render_st_focus():6299 · state_style():6377 · ai_token():6394 · run_ai_scan():6401 · run_strat_scan():6474 · run_ichi_scan():6506 · ai_chart():6542 · push_notes():6569 · strat_steps_html():6610 · conf_checks_html():6621 · render_ai_opps():6646 · _ext_sub():6840 · _ext_cell():6845 · _side_chip():6850 · _side_cell():6861 · render_ai_detail():6866
- L6958 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():6969 · toast_later():6974 · flush_toasts():6979 · orders_check():6984 · _demo_sig():7000 · _orders_live_impl():7009 · demo_state():7036 · demo_resolve():7046 · demo_order():7066 · demo_limit():7119 · _log_col():7131 · _demo_actions():7137 · alloc_html():7203 · bot_profit_fig():7220 · _bot_when():7244 · _bots_body():7251 · render_bots_section():7397 · render_demo():7409 · px_step():7419 · result_line():7433 · sltp_inputs():7444 · _next_tp():7504 · orders_editor():7510 · _acct_opt():7556 · _demo_acc_cb():7560 · render_demo_accounts():7567 · _demo_create_form():7595 · _demo_manage():7622 · rc_resolve():7695 · rc_options():7714 · _san():7723 · _is_frac():7727 · risk_size():7732 · render_risk_calc():7755 · breach_html():7872 · _guard_keys():7888 · _guard_cb():7893 · pl_b():7906 · render_risk_panel():7919 · render_pending():8008 · _render_demo_body():8084
- L8418 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():8424 · div_settings_ui():8435 · div_guide_html():8490 · div_breakdown_html():8507 · _yf_period():8542
- L8548 Pair Lab: pl_cfg():8555 · pl_pairs():8562 · run_pair_lab():8575 · run_pair_detail():8602 · _pl_token():8614 · _pl_run_cb():8618 · _pl_to_bot_cb():8625 · _pl_kpi_row():8632 · render_pair_lab():8653 · render_pair_detail():8801
- L8879 Momentum rotation: ro_cfg():8884 · ro_universe():8893 · run_rotation():8900 · _ro_to_bot_cb():8917 · render_rotation():8922 · _worker_chip():9066 · _bot_uni_txt():9078 · _bot_size_txt():9085 · _bot_extra_html():9093 · _bot_auto_name():9151 · _bot_size_box():9162 · _flt_card():9170 · render_bot_form():9185 · _bot_form_special():9285 · _bot_add():9355 · render_short():9366 · render_own_filter():9388 · render_journal():9586
- L9641 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():9646 · _bt_quick_pick():9655 · _data_token():9661 · bt_cfg():9669 · _bt_xmin():9687 · _bt_reset():9693 · _bt_load():9703 · run_backtest():9736 · _bt_custom_rules():9757 · _bt_strategy_rules():9831 · _bt_strat_cb():9943 · _ichi_preset_cb():9950 · _bt_settings():9965 · _kpi():10024 · _bt_results():10029 · render_backtest():10273
- L10311 BÖLÜM: FOREX & HABERLER: _cal_sync():10316 · _cal_set():10320 · cal_currency_picker():10326 · render_calendar():10352 · render_forex():10427
- L10561 AKIŞ
- L10564 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():10580 · _entry_bg():10639 · _pw_norm():10662 · _pw_hash():10666 · _pw_check_raw():10672 · _pw_check():10683 · _same():10697 · _norm_email():10701 · _rec():10705 · _users_of():10711 · auth_store():10723 · auth_load():10754 · auth_user():10763 · _auth_write():10769 · auth_upsert():10789 · auth_remove():10811 · auth_save():10818 · owner_key():10823 · _temp_password():10831 · secrets_snippet():10835 · _auth_guard():10847 · _auth_locked():10852 · _auth_fail():10863 · _client_tag():10867 · auth_valid():10877 · is_owner():10898 · _sign_in():10902 · _auth_header():10960 · _auth_msg():10967 · _set_mode():10973 · _btn_link():10980 · _mask_email():10984 · _send_code():10989 · _where_hint():11010 · render_auth():11021 · _render_reset():11156 · _mail_temp_pw():11286 · users_admin():11300 · setup_status():11352 · imprint_html():11404 · render_footer():11442
- L11480 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():11485 · _vault_when():11489 · _vault_sum_txt():11497 · _vault_check():11503 · browser_vault():11538 · render_vault_prompt():11579 · storage_line_html():11614 · main():11681 · _mon():11719 · vtype_choice():11726 · checks_html():11745 · cycle_fig():11757 · yield_fig():11787 · debt_fig():11806 · timing_html():11824 · fair_value_html():11863 · render_value_model():11908 · render_model_drivers():12012 · render_value_future():12092 · parse_peers():12361 · render_peer_editor():12370 · render_value_peers():12409 · render_value_cycle():12519 · render_value_quality():12613

## backend.py — 3.314 Zeilen · BACKEND_VERSION 5.23
Speicher (lokal / GitHub [pulse_store]), Logins, Profile, Demo-Konten, Bots, Monitor, Mails
- L1 Anfang: _flock():58 · _FileLock [class]:83 · configure():122
- L132 1) Kalıcı depo: store_mode():138 · store_status():143 · _gh():149 · _local_path():160 · _local_read():164 · _local_mtime():172 · _local_write():181 · _kv_load():197 · kv_get():234 · kv_loaded():249 · _gh_put():258 · _push_one():284 · kv_put():308 · kv_flush():333 · kv_flush_async():343
- L355 2) E-posta (SMTP · Gmail uygulama şifresi): mail_ready():357 · send_mail():362 · otp_issue():399 · otp_cancel():415 · otp_check():420
- L439 3) Push (ntfy): new_topic():441 · push_server():445 · send_push():449
- L470 Kullanıcı profilleri (izleme listesi, alarmlar, bildirim ayarları …): notify_prefs():477 · profiles():487 · profile_get():491 · profile_put():495 · profile_remove():510
- L518 v5.13 — Short-Interest-Verlauf dauerhaft (Long Term): si_merge():528
- L575 Bildirim kutusu + gönderim: _state():581 · _state_save():589 · _inbox_box():595 · inbox_since():603 · deliver():608 · notify_once():647
- L658 4) İzleyici: _fmt():665 · _money():672 · alert_hit():687 · check_prices():708 · earnings_summary():739 · check_earnings():772 · check_macro():842 · _engine():890 · inst_ccy():895 · fx_mult():911 · demo_new():926 · demo_clean_name():935 · _demo_all():941 · _demo_user():946 · _bot_v514():981 · _bot_v515():1007 · demo_user():1019
- L1024 v5.12 — Browser-Sicherung (localStorage): server_blank():1034 · _acct_pristine():1043 · demo_blankish():1052 · backup_weight():1063 · profile_weight():1072 · user_gen():1079 · _server_copy():1085 · _backup_trim():1095 · backup_blob():1105 · _email_h():1121 · backup_summary():1125 · server_summary():1134 · backup_check():1140 · backup_restore():1172 · demo_accounts():1194 · _demo_save_user():1208 · demo_get():1218 · demo_put():1224 · demo_edit():1239 · _name_taken():1249 · demo_create():1254 · demo_switch():1275 · demo_rename():1287 · demo_delete():1302 · demo_reset():1320 · pos_orders():1342 · demo_set_orders():1349 · _apply_plan():1408 · demo_trade():1423 · demo_value():1500 · demo_stats():1545 · demo_open_risk():1558 · guard_default():1577 · guard_cfg():1582 · guard_limit():1604 · guard_period_start():1612 · guard_status():1619 · guard_locked():1642 · guard_eval():1647 · guard_check():1675 · guard_set():1685 · pend_list():1738 · pend_syms():1742 · pend_add():1746 · pend_reserved():1802 · pend_free():1808 · pend_cancel():1813 · pend_hit():1825 · pend_check():1835 · sym_market():1906 · market_label():1919 · _fut_open():1923 · _day_hours():1937 · market_open():1949 · market_next_open():1962 · market_status():1988 · _eq_point():2003 · bot_new():2012 · rot_month():2053 · rot_due():2057 · bot_stats():2062 · us_session_open():2076 · _bars15():2081 · _real():2105
- L2109 v5.12 — Ichimoku-Stage + bestes Paar automatisch: ichi_auto_pick():2116 · _pairs_rank():2154 · pairs_auto_list():2183 · bots_collect():2208 · _bot_used():2456 · bots_apply():2469 · _leg_trade():2613 · _pairs_apply():2627 · _rot_apply():2754 · _exit_reason():2833 · trail_spec():2853 · has_orders():2864 · apply_exits():2871 · _live_hit():2924 · orders_tick():2960 · _run_hooks():3033 · bots_tick():3044 · _bots_tick_acct():3059 · check_buzz():3141 · monitor_tick():3181 · worker_beat():3218 · worker_info():3227 · run_worker():3234 · _loop():3266 · start_monitor():3294 · monitor_status():3308

## engine.py — 10.037 Zeilen · ENGINE_VERSION 5.23
Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten
- L29 Biçim yardımcısı (Türkçe sayı): fmt_num():31 · _last():48 · _ok():56
- L61 Temel indikatör serileri: sma():63 · ema():68 · rsi():73 · stoch_k():82 · williams_r():89 · cci():96 · mfi():104 · macd():114 · atr():120 · boll_pctb():128 · relvol():135 · pct_ret():140 · _bench_rs():144 · _const():152 · find_indicators():236 · fmt_ind_value():264
- L280 KOŞUL MOTORU: suggested_condition():312 · normalize_conds():317 · cond_text():342 · needed():347 · compute_series():356 · _rhs():369 · eval_series():375 · eval_last():398
- L424 SWING TARAYICI: classify_setup():431 · trade_levels():449 · _score():478 · scan():488
- L530 PİYASA REJİMİ: market_regime():532 · _extra_need():584 · describe():593 · _bt_finish():622 · backtest():671 · wavetrend():802 · nadaraya_watson():812 · pivot_points():832 · divergences():856 · ranked_sr_zones():892 · bollinger():950 · stoch():958 · adx():968 · supertrend():982 · vidya():1009 · volatility_stop():1050 · obv():1078
- L1085 Formasyon tespiti — klasik grafik formasyonları: _slope():1087 · chart_patterns():1096 · _f():1194 · _g_momentum():1198 · _g_form():1257 · _g_volume():1286 · _g_rr():1325 · _g_trend():1379 · _g_volat():1417 · grade():1456 · _grade_text():1498 · _fit():1542 · _state():1555 · _vol_x():1567 · _close_pos():1573 · setup_patterns():1579 · _touches():1733 · _touch_idx():1744 · _prior_trend():1755 · _st_done():1764 · _gp():1795 · _st_rect():1799 · _st_res():1854 · _seq():1910 · _st_tri():1926 · _env_line():1980 · _st_flag():1989 · _st_hs():2064 · st_patterns():2114 · st_geometry():2155
- L2168 v5.11 — mum formasyonları (bonus): candle_patterns():2178 · candles_for():2255 · candle_text():2260 · confirm_15m():2270 · swing_plan():2330 · ai_cfg():2416 · ai_regime():2427 · ai_prefilter():2449 · strat_universe():2478 · ai_evaluate():2496 · _day_chg():2555 · ai_fresh_breakout():2567 · ai_apply_15m():2578 · ai_summary():2592 · _row():2665 · _vals():2681 · _d():2695 · financials():2706 · cagr():2744 · yoy():2756 · fin_ratios():2764
- L2795 kalite skorları: piotroski():2796 · altman_z():2828 · consistency():2855
- L2888 değerleme: hist_eps_drop():2889 · value_path():2906 · value_sensitivity():3044 · dcf():3060 · reverse_dcf():3080 · pe_band():3102
- L3130 döngüsellik: _drawdowns():3131 · cyclicality():3156 · seasonality():3200
- L3221 değer notu: _score_band():3227 · value_grade():3237
- L3330 grafik serileri: pe_series():3331 · underwater():3352 · altman_contrib():3358 · _med():3424 · _pctl():3429 · _last_ok():3434 · _industry_type():3441 · class_metrics():3456 · _metric_scores():3484 · classify_company():3507
- L3576 iskonto oranı: capm():3577 · wacc_calc():3583 · _shares():3592 · _method():3599 · blend():3609 · _year_end_price():3629
- L3644 1) döngüsel & emtia: normalized_earnings():3645 · pb_roe():3680 · zigzag():3711 · _fy_end():3744 · cycle_timing():3756
- L3895 2) defansif: dividend_stats():3896 · ddm_two_stage():3947 · _trend():3960 · _row_check():3969 · defensive_models():3973 · _bn():4066
- L4076 3) büyüme teknolojisi: target_margin_dcf():4077 · reverse_target_dcf():4099 · ev_sales_regression():4120 · growth_models():4146 · recurring_checks():4205
- L4224 4) sermaye yoğun & donanım: roic_series():4225 · eva_value():4233 · hist_ev_ebitda():4253 · capital_models():4262 · cyclical_checks():4365
- L4393 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4395 · vol_ratio():4440 · price_gaps():4451 · tf_kind():4492 · _ib_row():4501 · _slope_word():4505 · _ma_row():4513 · _rsi_row():4531 · _macd_row():4548 · _stoch_row():4566 · _boll_row():4582 · _dir_row():4607 · _adx_row():4622 · _vol_row():4635 · _atr_row():4651 · _wt_row():4663 · _nw_row():4679 · _zones_row():4695 · _div_row():4722 · _vwap_row():4737 · indicator_board():4764
- L4864 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():4869 · _spread():4874 · quarter_path():4896
- L5032 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5038 · fiscal_quarters():5047 · _med_d():5203 · hist_rev_drop():5208 · hist_cagr():5219 · driver_hist():5227 · driver_trough():5319 · driver_margin_defaults():5327 · driver_defaults():5339 · driver_path():5365 · driver_sensitivity():5560 · setup_geometry():5586 · order_blocks():5662 · volume_spikes():5751 · bot_cfg():5826 · bot_signal_ai():5847 · bot_signal_filter():5891 · bot_slot():5913 · pair_slot():5921 · bot_size():5928 · bot_manage():5949 · ichi_bot_params():6102 · ichi_market_params():6107 · ichi_market_name():6116 · strat_params():6128 · strat_info():6165
- L6324 Doppelter Donchian: donchian_series():6325 · donchian_sim():6351 · _vx_at():6374 · strat_donchian():6386
- L6440 Flagge nach starkem Anstieg: _flag_at():6441 · strat_flag():6479
- L6532 Ichimoku (v5.1): ichimoku_series():6533 · ichi_kumo_ages():6550 · ichi_fresh_trigger():6566 · ichi_grade():6581 · ichi_age_text():6593 · _ichi_ok():6605 · _ichi_trend_ok():6615 · _ichi_bounce():6627 · _ichi_weekly_masks():6640 · _ichi_rule_masks():6663 · _ichi_rule_note():6679 · _ichi_classic():6693 · _ichi_staged_flags():6759 · _ichi_staged():6772 · strat_ichimoku():6854 · ichi_status():6882 · kijun_stop():6917 · cloud_stop():6933
- L6957 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():6958 · wavetrend_series():6978 · _wt_cross_up():6989 · _wt_touch():6994 · _wt_sig_at():6998 · strat_wavetrend():7013
- L7057 plan, teyitler, skor: strat_plan():7058 · _weekly():7164 · _ck():7182 · check_15m():7191 · checks_score():7202 · strat_checks():7213 · _strat_score():7487 · strat_evaluate():7491 · strat_apply_15m():7521 · strat_summary():7533 · strat_fresh():7559 · bot_signal_strat():7571 · channel_stop():7643
- L7657 grafikte çizim: _steps():7658 · strategy_geometry():7668
- L7904 backtest: describe_strategy():7910 · _bt_ichi_staged():7957 · backtest_strategy():8082 · cmf():8327 · momentum():8336 · vw_macd():8341 · div_inds():8403 · div_ind_text():8409 · div_series():8420 · div_context():8454 · _div_at():8473 · div_scan():8542 · div_signal_at():8556 · div_pack():8576 · div_targets():8598 · _div_hit_rows():8612 · strat_divergence():8625 · div_many():8712 · div_ind_stats():8741 · pair_key():8861 · pair_parse():8865 · pair_cfg():8879 · eg_pvalue():8897 · _ols():8910 · adf_t():8920 · half_life():8940 · eg_test():8955 · _pair_idx():8969 · pair_frame():8978 · pair_zscore():8990 · pair_backtest():9020 · pair_verdict():9120 · pair_analyze():9151 · pair_rank_key():9185 · pair_signal_live():9194 · rot_cfg():9256 · rot_universe():9272 · rot_frame():9285 · rot_scores():9304 · rot_pick():9340 · _month_last():9357 · _rot_risk_on():9365 · rot_backtest():9375 · rot_rank():9466 · _first_ok():9513 · _clamp():9521 · _bitem():9525 · core_inputs():9530 · _mult():9603 · core_models():9618 · _in_band():9666 · merge_methods():9670 · value_label():9692
- L9704 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():9747 · yoy_weekly():9758 · _nearest():9781 · si_frame():9792 · si_kpis():9849 · _ts_naive():9885 · _split_factor():9890 · si_split_adjust():9899 · _anchor_curve():9942 · si_fill():9954

## mock_data.py — 5.854 Zeilen · DATA_VERSION 5.23
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():76 · _pmap():101 · _num():110 · _g():118
- L127 Sembol evreni: _build_names():292 · company_name():316 · company_sector():320 · logo_url():324 · _seed():332
- L337 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():349 · _synth():361
- L384 Düşük seviye çekiciler: _clean_ohlc():386 · _split_batch():406 · _download():433 · _batch_short():447 · _batch_long():452 · _split_map():456 · get_history_max():467 · get_history():483 · get_ohlc():502 · _synth_intraday():514 · get_intraday():545 · add_emas():564
- L573 Fiyat özetleri (toplu): _ts_in():585 · us_hours():595 · _prev_session():613 · _et_min_de():623 · ext_window():630 · us_regular_open():648 · ext_eligible():655 · market_phase():664 · _ext_phase_of():683 · _batch_ext():703 · _batch_ext5():710 · _ext_pick():716 · get_ext_quotes():788 · get_ext():822 · get_quotes():843 · _batch_live():876 · get_live_quotes():880 · get_quote():906 · _mock_index_item():917 · get_index_summary():926
- L945 Şirket / sembol detayı: _fi_get():947 · _ts():963 · _type_desc():976 · _real_detail():983 · _mock_detail():1057 · get_company_detail():1090
- L1103 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1112 · _age():1117 · _thumb_url():1128 · _parse_news_item():1139 · get_company_news():1174 · get_watchlist_news():1190 · _search_news():1204 · _top_score():1239 · _top_pick():1247 · get_forex_news():1267
- L1314 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1336 · _calendar_all():1341 · _cal_tokens():1418 · cal_num():1425 · cal_eval():1438 · _tv_fmt():1452 · _tv_calendar():1467 · _attach_actuals():1502 · get_calendar_rows():1541
- L1590 Makro şerit, pariteler: _series_or_synth():1592 · get_macro_strip():1600 · fx_all():1622 · fx_pairs():1626 · fx_pair_for_symbol():1630 · fx_symbol():1635 · fx_meta():1639 · get_fx_list():1646 · get_fx_history():1658
- L1666 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1668 · get_sector_performance():1672 · get_sector_month_perf():1679 · get_sector_constituents():1694
- L1709 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():1712 · get_earnings_map():1731 · earnings_days():1751
- L1763 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():1765 · _fallback_movers():1778 · get_top_movers():1785 · get_top_losers():1797 · _mv_queries():1824 · _mv_screen():1847 · _mv_trending():1867 · mv_region():1883 · _mv_row():1893 · _mv_fill_ext():1922 · _mv_mock_pool():1973 · get_mover_pool():1991 · mv_default_session():2021 · rank_movers():2028 · get_movers():2052
- L2063 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2070
- L2077 Yaklaşan IPO'lar: _mock_ipos():2079 · get_upcoming_ipos():2093
- L2139 Fear & Greed (CNN): _fg_label():2141 · get_fear_greed():2155
- L2177 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2180
- L2221 Sembol arama (yerel + Yahoo Search): _local_type():2227 · search_symbols():2242
- L2272 Teşhis: get_data_health():2275 · _num_money():2304 · _nasdaq_screener():2320 · _snapshot_fallback():2335 · get_market_snapshot():2355 · get_daily_batch():2387 · get_intraday_batch():2408 · _rss_fetch():2437 · _rss_to_items():2469 · _yahoo_rss():2498 · _google_rss():2507 · _dedupe_news():2515
- L2526 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2528 · get_statements():2544 · _fiscal_year0():2563 · _pct_val():2576 · get_analyst():2584 · get_dividends():2749 · get_risk_free():2762 · peer_group():2776 · is_cyclical_industry():2784 · peer_universe():2789 · peer_source():2815 · get_peers():2829 · usd_rate():2862 · _okv():2899 · _info_safe():2907 · _px_for():2928 · _snap_cap():2945 · _val_from_info():2957 · _val_fill():2998 · get_valuation():3078 · get_valuations():3111 · _sec_get():3154 · _sec_cik_map():3161 · sec_cik():3171 · _sec_filings():3181 · _local():3198 · sec_parse_instance():3202 · sec_parse_labels():3242 · _humanize():3276 · _sec_label():3288 · _days():3299 · sec_revenue_breakdown():3306 · sec_kpis():3377 · _sec_folder():3441 · _sec_filing_data():3446 · get_revenue_breakdown():3473
- L3520 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():3523
- L3623 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():3626 · _sec_instant_series():3763 · _sec_periods():3811 · get_sec_quarterly():3825 · get_yf_quarterly_fin():3894 · _f_or_none():3948 · us_today():3953 · _nasdaq_earn_day():3957 · _finnhub_earn():3998 · earnings_week_start():4020 · get_earnings_week():4030 · _earn_scan():4049 · _yf_earn_dates():4061 · earnings_verdict():4083 · _earnings_info():4093 · get_earnings_info():4230 · uw_token():4270 · uw_status():4274 · _uw_get():4278 · get_uw_darkpool():4303 · text_sentiment():4397 · _mentions():4420 · _reddit_token():4437 · _reddit_posts():4454 · get_reddit_trending():4492 · _stocktwits():4516 · x_token():4545 · _gate_ok():4554 · _gate_fail():4559 · _gate_ok_reset():4566 · _gate_msg():4570 · _x_posts():4578 · finnhub_key():4613 · _finnhub_social():4617 · _score_posts():4669 · sentiment_label():4691 · hype_level():4697 · _social_sentiment():4712 · get_sentiment():4812 · sentiment_reset():4830 · news_text_score():4906 · news_type():4920 · _nitem():4932 · alphavantage_key():4944 · brave_key():4948 · _rss_news():4952 · _gated():4968 · _news_google():4986 · _news_yahoo():4992 · _news_sa():4997 · _news_nasdaq():5002 · _news_finnhub():5006 · _news_av():5027 · _brave_get():5061 · _brave_ts():5066 · _news_brave():5082 · _x_web():5098 · _sec_8k():5122 · get_wsb_top():5168 · get_stocktwits_trending():5187 · _news_scan():5206 · _news_pulse():5249 · get_news_pulse():5293 · _rate_score():5312 · hype_index():5317 · overall_sentiment():5390 · get_market_pulse():5405 · market_pulse_reset():5424 · _sec_ttm():5442 · _sec_annual():5482 · get_latest_basis():5496
- L5558 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():5603 · _finra_sym():5620 · finra_rows():5624 · _finra_si():5642 · get_share_profile():5672 · si_settlements():5721 · _mock_si():5736 · get_short_interest():5753 · si_schedule():5786
- L5799 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():5804 · _mock_vix_bars():5823 · get_vix():5842

## chart.py — 2.659 Zeilen · CHART_VERSION 5.23 · UI_VERSION 5.23
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():834 · _list_version():842 · list_versions():847 · _list_component():859 · list_available():887 · sortable_list():891 · _macro_html():1051 · _macro_version():1058 · macro_versions():1063 · _macro_component():1076
- L1108 v5.12 — Browser-Sicherung (localStorage): _vault_component():1150 · vault():1164
- L1179 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():1893 · semis_html():1898 · si_html():1903 · _ms_lt():1909 · _lt_ser():1917 · vix_data():1922 · vix_html():1969 · econ_html():2513 · macro_available():2585 · macro_map():2589 · render_chart():2599 · check_alerts():2623 · alert_text():2657

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.23
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.568 Zeilen · ECON_VERSION 5.23
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():128 · _now():367 · _num():371 · _get():381 · _get_retry():394 · set_fred_key():409 · _note():418 · _rnd():422 · _parse_date():429 · parse_fred_csv():442 · _monthly_avg():463 · _looks_daily():473 · parse_fred_json():480 · fetch_fred_one():496 · parse_fred_multi():533 · _fred_batch():559 · fetch_fred():582 · _sdmx_rows():647 · _period_to_date():659 · fetch_ecb():674 · _imf_alias():713 · parse_imf_all():719 · fetch_imf():744 · _wb_rows():768 · parse_wb_latest():776 · parse_wb_gold():791 · parse_wb_agg():815 · parse_wb_years():827 · parse_wb_quarters():840 · fetch_wb():852 · parse_oecd_gdpq():906 · fetch_oecd():944 · parse_oecd_m():990 · fetch_oecd_m():1020 · fetch_bis():1042 · fetch_yahoo():1060 · _gidx():1089 · transform():1098 · encode():1132 · _parse_ref():1155 · resolve():1170 · _cinfo():1219 · _g20():1224 · _plabel():1228 · xbars():1237 · _xbars1():1246 · heat():1318 · meta():1360 · build_payload():1365 · _snap_path():1406 · load_snapshot():1410 · save_snapshot():1419 · _usable():1431 · refresh():1435 · _set_snap():1489 · _bg_refresh():1495 · start_refresh():1508 · get_econ():1518 · is_loading():1560 · reset_cache():1565

## worker.py — 150 Zeilen · WORKER_VERSION 5.23
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 184 Zeilen · BROKER_VERSION 5.23
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · install():177

## backtest_app.py — 743 Zeilen
Backtest Lab — eigene Streamlit-App (Oberfläche); Rechnen in btlab/
- L88 Speicher, Daten, Zugang: _secret():89 · get_store():97 · _yahoo():105 · CachedYahoo [class]:109 · get_source():119 · gate():126
- L140 Formatierung: fmt():141 · cls():153 · badge():163
- L169 Formular: _opt():170 · _decimals():177 · group_inputs():182 · form():207 · _load_rec_cached():308 · load_rec():313 · ledger_df():319
- L327 Ergebnisse: metrics_table():328 · equity_chart():353 · dd_chart():365 · regime_tables():379 · trade_log():429 · hold_tab():446 · _chart_payload():500 · chart_tab():504 · model_note():532 · show_result():544 · run_now():637 · intro():653 · history_view():672 · run_picker():690 · main():717

## btlab/config.py — 533 Zeilen
Backtest Lab: Einstellungen, Optionen, Ein-Änderung-Regel (diff)
- L1 Anfang: _c():40 · _n():45 · _i():50
- L54 strateji parametreleri (engine sınırlarıyla aynı)
- L113 filtreler
- L180 çıkışlar: strat_label():267 · spec_of():271 · field():275 · is_crypto():285 · visible():293 · _cast():309 · _num():325 · norm_group():333 · _compat():353 · default_cfg():378 · normalize():388 · clean_tickers():412 · flatten():421 · diff():434 · primary():445 · describe():465 · nice_key():473 · fmt_num():479 · nice_val():486 · cfg_hash():504 · _active():509 · summary():522

## btlab/universe.py — 193 Zeilen
Backtest Lab: Universen (S&P 500 / Nasdaq-100 historisch, Russell 2000, Krypto, eigene Liste)
- L1 Anfang: yahoo_sym():39 · _get():43 · _flat_cols():50 · parse_constituents():56 · parse_changes():63 · reconstruct():82 · is_member():97 · parse_iwm():107 · _cached():121 · resolve():130 · _done():188

## btlab/data.py — 129 Zeilen
Backtest Lab: Kursdaten (Yahoo / Pickle), Fingerabdruck
- L1 Anfang: clean():16 · PickleSource [class]:37 · YahooSource [class]:69 · fingerprint():108 · calendar():117 · realized_vol():126

## btlab/strategies.py — 330 Zeilen
Backtest Lab: Signale 1:1 aus engine.py (Gen.at), Pattern breakout (AIGen)
- L1 Anfang: strat_params():21 · make():48 · _Base [class]:54 · Gen [class]:106 · AIGen [class]:248 · asof_true():301 · plan():309

## btlab/exits.py — 275 Zeilen
Backtest Lab: Ausstiegsmotor (Strategie-Standard + Stop / Ziel / Trailing / Zeit)
- L1 Anfang: _ok():23 · simulate():27 · _g():219 · _trail_name():226 · why_text():245

## btlab/filters.py — 195 Zeilen
Backtest Lab: Marktregime (nur Vergangenheitsdaten) und Einstiegsfilter
- L1 Anfang: hysteresis():16 · Market [class]:33 · allow():128 · vol_scale():188

## btlab/sim.py — 419 Zeilen
Backtest Lab: ein Lauf (Universum → Daten → Signale → Filter → Ausstieg → Kennzahlen → Regime)
- L1 Anfang: _gen():34 · _noop():48 · run():52 · _trade():266 · trades_frame():338 · _checks():345 · _warnings():374 · _seal():386 · verdict():398

## btlab/metrics.py — 242 Zeilen
Backtest Lab: Kennzahlen, Portfoliomodell, Deflated Sharpe
- L1 Anfang: norm_cdf():23 · norm_ppf():27 · daily_book():55 · _unit_path():95 · risk_returns():123 · side_returns():162 · returns():176 · kpis():181 · exposure():215 · deflated_sharpe():228

## btlab/regime.py — 232 Zeilen
Backtest Lab: Regime-Analyse, Ex-post-Bärenphasen, Vorschläge (je eine Änderung)
- L1 Anfang: expost_phases():20 · detection_lag():51 · _pf():65 · matrix():70 · gap_stats():94 · _row():111 · suggestions():118 · bull_bear_table():221

## btlab/checks.py — 152 Zeilen
Backtest Lab: Lookahead-Test (abgeschnittene Daten), Ausführung, Daten, Stichprobe
- L1 Anfang: _same():19 · lookahead_signals():32 · _brief():61 · lookahead_market():68 · execution():98 · data_quality():121 · sample_size():136 · market_builder():143

## btlab/chartdata.py — 402 Zeilen
Backtest Lab: Trade-Chart-Daten (Indikatoren, Filterstreifen, Trades, Stop-Verlauf) → assets/
- L1 Anfang: _fin():28 · _r():35 · _s():39 · _Win [class]:44 · _labels():63 · _stock_state():70 · _decimals():81 · _indicators():86 · _shapes():185 · build():219 · chart_height():384 · html():389 · frame_height():399

## btlab/store.py — 355 Zeilen
Backtest Lab: Speicher (lokal / GitHub btlab/), ledger.csv, LAB_NOTES.md
- L1 Anfang: _jsonable():30 · ledger_row():47 · _csv():68 · _dev_only():72 · hold_bytes():79 · hold_load():89 · _Base [class]:97 · LocalStore [class]:189 · GitHubStore [class]:217 · _f():288 · _num():300 · hold_txt():308 · _effect():317 · notes():327

## btlab/cli.py — 142 Zeilen
Backtest Lab: Kommandozeile für Claude
- L1 Anfang: _store():24 · _set():38 · main():53

