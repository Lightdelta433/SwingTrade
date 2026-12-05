# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 12.704 Zeilen · APP_VERSION 5.28
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():77 · _reload_lock():84 · _stale_opt():89
- L130 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():132 · _boot_config():145 · _monitor_boot():179
- L187 Tasarım sabitleri
- L235 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():240 · _light_fig():252 · plot():266 · picked_x():278 · table():293 · button():297 · toggle():301 · lmap():328 · H():333
- L342 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():348 · _qp():401 · _pl_v514():425 · _profile_of_session():443 · _profile_load():474 · _save_state():514 · link():609 · _consume():615 · anchor():636 · reorder_merge():643 · apply_move():655 · move_item():676
- L738 Biçim yardımcıları: safe_url():740 · esc():745 · tr():750 · pct():760 · chg():770 · ext_html():781 · ext_text():787 · ext_row():792 · px_when():797 · pdec():811 · money():821 · big():829 · col():842 · avatar():849 · svg_spark():865 · src_chip():880 · badge():888 · seg():892 · step_head():917
- L923 Stil
- L1846 Grafikler: _layout():1848 · _rangebreaks():1858 · handle_chart_event():1888 · apply_pending_tf():1916 · render_big_chart():1925 · candle_label():1954 · price_chart():1962 · compute_tech():1995 · gauge():2021 · pivots():2036
- L2045 Üst bar + arama: render_search():2073 · theme_vars():2201 · theme_css():2215 · panel():2233 · notes_body():2239 · _notify_save():2271 · notify_settings():2286 · notify_pull():2376 · _pulse_live_impl():2413 · account_body():2426 · render_sidebar():2477 · render_header():2504 · health_panel():2530
- L2547 BÖLÜM: PİYASALAR: range_controls():2549 · period_stats():2564
- L2579 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():2585 · _est_snapshot():2592 · earnings_card():2600 · _ecal_item():2703 · _ecal_slot():2734 · render_earnings_week():2746 · _next_earn_txt():2813 · render_chart_panel():2827 · grade_color():2914 · _grade_cached():2928 · _toggle_ind():2932 · render_tech():2937 · render_sr():3029 · news_link():3062 · news_rows():3071
- L3094 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3096 · list_event():3108 · _wl_set():3119 · watch_list_ui():3128 · _wl_resolve():3165 · _wl_pick():3188 · _wl_label():3204 · render_watchlist_compact():3209 · squarify():3257 · html_treemap():3300 · heat_color():3322 · render_sector_block():3327 · render_sector_map():3345 · _mv_cap_txt():3379 · render_movers():3385 · _macro_fallback():3462 · _macro_section():3480 · _econ_section():3522 · _econ_mp():3545 · _econ_render():3552 · _econ_poll_impl():3569 · render_piyasalar():3593
- L3657 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():3659 · value_bundle():3709 · vp_state():3817 · vp_kwargs():3898 · build_path():3928 · _vg_changed():3941 · _vg_reset():3957 · render_basis():3967 · value_cfg():3999 · _model_kwargs():4106 · fin_bar_chart():4110 · rgba():4128 · _clean():4136 · bar_fig():4140 · line_fig():4171 · eps_proj_fig():4191 · peer_scatter():4221 · fair_path_chart():4262 · quarter_bar_fig():4344 · _src_badge():4370 · render_quarters():4382 · _cell():4487 · _nm():4507 · _vmark():4512 · render_value():4523 · render_value_head():4560 · _qv():4629
- L4641 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():4652 · quarters_fig():4658 · _fy_tag():4712 · render_fund_quarters():4717 · _quarter_table():4776 · render_analyst_panel():4834
- L4943 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():4974 · _fd_close():4978 · _fd_year_cb():4988 · _fd_cat_cb():4998 · _fd_chg():5004 · fd_fig():5016 · render_fund_drill():5063 · render_value_fundamentals():5213 · _sc_chg():5278 · _fund_rest():5284 · fmt_count():5329 · _fy_label():5342 · render_revenue_mix():5349
- L5443 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():5448 · _ms():5461 · _rnd():5469 · render_lt_semis():5477 · _si_options():5506 · _si_label():5516 · _si_fmt_sh():5521 · si_data():5529 · render_lt_short():5557 · render_lt_vix():5620 · _quote_box():5634 · render_lt_quote():5642 · render_longterm():5652
- L5707 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():5710 · get_regime():5723 · _flt_reset():5734 · cond_editor():5743 · render_filter_editor():5768
- L5799 kayıtlı filtreler: flt_snapshot():5800 · apply_pending_filter():5807 · render_saved_filters():5827 · _seed_journal():5888 · opp_chart():5901
- L5921 YAPAY ZEKA TRADE FIRSATLARI: _pl():5941 · _plf():5945 · st_overlay():5950 · _bar_date():6032 · render_flow_box():6039 · _sbar():6116 · render_market_pulse():6122 · render_sentiment_box():6195 · _pulse_section():6305 · strat_legend():6315 · render_st_focus():6337 · state_style():6415 · ai_token():6432 · run_ai_scan():6439 · run_strat_scan():6512 · run_ichi_scan():6544 · ai_chart():6580 · push_notes():6607 · strat_steps_html():6648 · conf_checks_html():6659 · render_ai_opps():6684 · _live_pc():6878 · _side_chip():6886 · _side_cell():6897 · render_ai_detail():6902
- L6995 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():7006 · toast_later():7011 · flush_toasts():7016 · orders_check():7021 · _demo_sig():7037 · _orders_live_impl():7046 · demo_state():7073 · demo_resolve():7083 · demo_order():7103 · demo_limit():7156 · _log_col():7168 · _demo_actions():7174 · alloc_html():7240 · bot_profit_fig():7257 · _bot_when():7281 · _bots_body():7288 · render_bots_section():7433 · render_demo():7445 · px_step():7455 · result_line():7469 · sltp_inputs():7480 · _next_tp():7540 · orders_editor():7546 · _acct_opt():7592 · _demo_acc_cb():7596 · render_demo_accounts():7603 · _demo_create_form():7631 · _demo_manage():7658 · rc_resolve():7731 · rc_options():7750 · _san():7759 · _is_frac():7763 · risk_size():7768 · render_risk_calc():7791 · breach_html():7908 · _guard_keys():7924 · _guard_cb():7929 · pl_b():7942 · render_risk_panel():7955 · render_pending():8044 · _render_demo_body():8120
- L8448 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():8454 · div_settings_ui():8465 · div_guide_html():8520 · div_breakdown_html():8537 · _yf_period():8572
- L8578 Pair Lab: pl_cfg():8585 · pl_pairs():8592 · run_pair_lab():8605 · run_pair_detail():8632 · _pl_token():8644 · _pl_run_cb():8648 · _pl_to_bot_cb():8655 · _pl_kpi_row():8662 · render_pair_lab():8683 · render_pair_detail():8831
- L8909 Momentum rotation: ro_cfg():8914 · ro_universe():8923 · run_rotation():8930 · _ro_to_bot_cb():8947 · render_rotation():8952 · _worker_chip():9096 · _bot_uni_txt():9108 · _bot_size_txt():9115 · _bot_extra_html():9123 · _bot_auto_name():9181 · _bot_size_box():9192 · _flt_card():9200 · render_bot_form():9215 · _bot_form_special():9315 · _bot_add():9385 · render_short():9396 · render_own_filter():9418 · render_journal():9616
- L9671 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():9676 · _bt_quick_pick():9685 · _data_token():9691 · bt_cfg():9699 · _bt_xmin():9717 · _bt_reset():9723 · _bt_load():9733 · run_backtest():9766 · _bt_custom_rules():9787 · _bt_strategy_rules():9861 · _bt_strat_cb():9973 · _ichi_preset_cb():9980 · _bt_settings():9995 · _kpi():10054 · _bt_results():10059 · render_backtest():10303
- L10341 BÖLÜM: FOREX & HABERLER: _cal_sync():10346 · _cal_set():10350 · cal_currency_picker():10356 · render_calendar():10382 · render_forex():10457
- L10591 AKIŞ
- L10594 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():10610 · _entry_bg():10669 · _pw_norm():10692 · _pw_hash():10696 · _pw_check_raw():10702 · _pw_check():10713 · _same():10727 · _norm_email():10731 · _rec():10735 · _users_of():10741 · auth_store():10753 · auth_load():10784 · auth_user():10793 · _auth_write():10799 · auth_upsert():10819 · auth_remove():10841 · auth_save():10848 · owner_key():10853 · _temp_password():10861 · secrets_snippet():10865 · _auth_guard():10877 · _auth_locked():10882 · _auth_fail():10893 · _client_tag():10897 · auth_valid():10907 · is_owner():10928 · _sign_in():10932 · _auth_header():10990 · _auth_msg():10997 · _set_mode():11003 · _btn_link():11010 · _mask_email():11014 · _send_code():11019 · _where_hint():11040 · render_auth():11051 · _render_reset():11186 · _mail_temp_pw():11316 · users_admin():11330 · setup_status():11382 · imprint_html():11434 · render_footer():11472
- L11510 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():11515 · _vault_when():11519 · _vault_sum_txt():11527 · _vault_check():11533 · browser_vault():11568 · render_vault_prompt():11609 · storage_line_html():11644 · main():11711 · _mon():11749 · vtype_choice():11756 · checks_html():11775 · cycle_fig():11787 · yield_fig():11817 · debt_fig():11836 · timing_html():11854 · fair_value_html():11893 · render_value_model():11938 · render_model_drivers():12042 · render_value_future():12122 · parse_peers():12391 · render_peer_editor():12400 · render_value_peers():12439 · render_value_cycle():12557 · render_value_quality():12651

## backend.py — 3.314 Zeilen · BACKEND_VERSION 5.28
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

## engine.py — 10.074 Zeilen · ENGINE_VERSION 5.28
Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten
- L29 Biçim yardımcısı (Türkçe sayı): fmt_num():31 · _last():48 · _ok():56
- L61 Temel indikatör serileri: sma():63 · ema():68 · rsi():73 · stoch_k():82 · williams_r():89 · cci():96 · mfi():104 · macd():114 · atr():120 · boll_pctb():128 · relvol():135 · pct_ret():140 · _bench_rs():144 · _const():152 · find_indicators():236 · fmt_ind_value():264
- L280 KOŞUL MOTORU: suggested_condition():312 · normalize_conds():317 · cond_text():342 · needed():347 · compute_series():356 · _rhs():369 · eval_series():375 · eval_last():398
- L424 SWING TARAYICI: classify_setup():431 · trade_levels():449 · _score():478 · scan():488
- L530 PİYASA REJİMİ: market_regime():532 · _extra_need():584 · describe():593 · _bt_finish():622 · backtest():671 · wavetrend():802 · nadaraya_watson():812 · pivot_points():832 · divergences():856 · ranked_sr_zones():892 · bollinger():950 · stoch():958 · adx():968 · supertrend():982 · vidya():1009 · volatility_stop():1050 · obv():1078
- L1085 Formasyon tespiti — klasik grafik formasyonları: _slope():1087 · chart_patterns():1096 · _f():1194 · _g_momentum():1198 · _g_form():1257 · _g_volume():1286 · _g_rr():1325 · _g_trend():1379 · _g_volat():1417 · grade():1456 · _grade_text():1498 · _fit():1542 · _state():1555 · _vol_x():1567 · _close_pos():1573 · setup_patterns():1579 · _touches():1733 · _touch_idx():1744 · _prior_trend():1755 · _st_done():1764 · _gp():1795 · _st_rect():1799 · _st_res():1854 · _seq():1910 · _st_tri():1926 · _env_line():1980 · _st_flag():1989 · _st_hs():2064 · st_patterns():2114 · st_geometry():2155
- L2168 v5.11 — mum formasyonları (bonus): candle_patterns():2178 · candles_for():2255 · candle_text():2260 · confirm_15m():2270 · swing_plan():2330 · ai_cfg():2416 · ai_regime():2427 · ai_prefilter():2449 · strat_universe():2478 · ai_evaluate():2496 · _day_chg():2555 · ai_fresh_breakout():2567 · ai_apply_15m():2578 · ai_summary():2592 · _row():2665 · _vals():2681 · _d():2695 · financials():2706 · cagr():2744 · yoy():2756 · fin_ratios():2764 · _share_chg():2794 · _money():2806 · _arrow():2817
- L2823 kalite skorları: piotroski():2824 · altman_z():2864 · consistency():2891
- L2924 değerleme: hist_eps_drop():2925 · value_path():2942 · value_sensitivity():3080 · dcf():3096 · reverse_dcf():3116 · pe_band():3138
- L3166 döngüsellik: _drawdowns():3167 · cyclicality():3192 · seasonality():3236
- L3257 değer notu: _score_band():3263 · value_grade():3273
- L3366 grafik serileri: pe_series():3367 · underwater():3388 · altman_contrib():3394 · _med():3460 · _pctl():3465 · _last_ok():3470 · _industry_type():3477 · class_metrics():3492 · _metric_scores():3520 · classify_company():3543
- L3612 iskonto oranı: capm():3613 · wacc_calc():3619 · _shares():3628 · _method():3635 · blend():3645 · _year_end_price():3665
- L3680 1) döngüsel & emtia: normalized_earnings():3681 · pb_roe():3716 · zigzag():3747 · _fy_end():3780 · cycle_timing():3792
- L3931 2) defansif: dividend_stats():3932 · ddm_two_stage():3983 · _trend():3996 · _row_check():4005 · defensive_models():4009 · _bn():4102
- L4112 3) büyüme teknolojisi: target_margin_dcf():4113 · reverse_target_dcf():4135 · ev_sales_regression():4156 · growth_models():4182 · recurring_checks():4241
- L4260 4) sermaye yoğun & donanım: roic_series():4261 · eva_value():4269 · hist_ev_ebitda():4289 · capital_models():4298 · cyclical_checks():4401
- L4429 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4431 · vol_ratio():4476 · price_gaps():4487 · tf_kind():4528 · _ib_row():4537 · _slope_word():4541 · _ma_row():4549 · _rsi_row():4567 · _macd_row():4584 · _stoch_row():4602 · _boll_row():4618 · _dir_row():4643 · _adx_row():4658 · _vol_row():4671 · _atr_row():4687 · _wt_row():4699 · _nw_row():4715 · _zones_row():4731 · _div_row():4758 · _vwap_row():4773 · indicator_board():4800
- L4900 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():4905 · _spread():4910 · quarter_path():4932
- L5068 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5074 · fiscal_quarters():5083 · _med_d():5240 · hist_rev_drop():5245 · hist_cagr():5256 · driver_hist():5264 · driver_trough():5356 · driver_margin_defaults():5364 · driver_defaults():5376 · driver_path():5402 · driver_sensitivity():5597 · setup_geometry():5623 · order_blocks():5699 · volume_spikes():5788 · bot_cfg():5863 · bot_signal_ai():5884 · bot_signal_filter():5928 · bot_slot():5950 · pair_slot():5958 · bot_size():5965 · bot_manage():5986 · ichi_bot_params():6139 · ichi_market_params():6144 · ichi_market_name():6153 · strat_params():6165 · strat_info():6202
- L6361 Doppelter Donchian: donchian_series():6362 · donchian_sim():6388 · _vx_at():6411 · strat_donchian():6423
- L6477 Flagge nach starkem Anstieg: _flag_at():6478 · strat_flag():6516
- L6569 Ichimoku (v5.1): ichimoku_series():6570 · ichi_kumo_ages():6587 · ichi_fresh_trigger():6603 · ichi_grade():6618 · ichi_age_text():6630 · _ichi_ok():6642 · _ichi_trend_ok():6652 · _ichi_bounce():6664 · _ichi_weekly_masks():6677 · _ichi_rule_masks():6700 · _ichi_rule_note():6716 · _ichi_classic():6730 · _ichi_staged_flags():6796 · _ichi_staged():6809 · strat_ichimoku():6891 · ichi_status():6919 · kijun_stop():6954 · cloud_stop():6970
- L6994 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():6995 · wavetrend_series():7015 · _wt_cross_up():7026 · _wt_touch():7031 · _wt_sig_at():7035 · strat_wavetrend():7050
- L7094 plan, teyitler, skor: strat_plan():7095 · _weekly():7201 · _ck():7219 · check_15m():7228 · checks_score():7239 · strat_checks():7250 · _strat_score():7524 · strat_evaluate():7528 · strat_apply_15m():7558 · strat_summary():7570 · strat_fresh():7596 · bot_signal_strat():7608 · channel_stop():7680
- L7694 grafikte çizim: _steps():7695 · strategy_geometry():7705
- L7941 backtest: describe_strategy():7947 · _bt_ichi_staged():7994 · backtest_strategy():8119 · cmf():8364 · momentum():8373 · vw_macd():8378 · div_inds():8440 · div_ind_text():8446 · div_series():8457 · div_context():8491 · _div_at():8510 · div_scan():8579 · div_signal_at():8593 · div_pack():8613 · div_targets():8635 · _div_hit_rows():8649 · strat_divergence():8662 · div_many():8749 · div_ind_stats():8778 · pair_key():8898 · pair_parse():8902 · pair_cfg():8916 · eg_pvalue():8934 · _ols():8947 · adf_t():8957 · half_life():8977 · eg_test():8992 · _pair_idx():9006 · pair_frame():9015 · pair_zscore():9027 · pair_backtest():9057 · pair_verdict():9157 · pair_analyze():9188 · pair_rank_key():9222 · pair_signal_live():9231 · rot_cfg():9293 · rot_universe():9309 · rot_frame():9322 · rot_scores():9341 · rot_pick():9377 · _month_last():9394 · _rot_risk_on():9402 · rot_backtest():9412 · rot_rank():9503 · _first_ok():9550 · _clamp():9558 · _bitem():9562 · core_inputs():9567 · _mult():9640 · core_models():9655 · _in_band():9703 · merge_methods():9707 · value_label():9729
- L9741 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():9784 · yoy_weekly():9795 · _nearest():9818 · si_frame():9829 · si_kpis():9886 · _ts_naive():9922 · _split_factor():9927 · si_split_adjust():9936 · _anchor_curve():9979 · si_fill():9991

## mock_data.py — 6.176 Zeilen · DATA_VERSION 5.28
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():76 · _pmap():101 · _num():110 · _g():118
- L127 Sembol evreni: _build_names():292 · company_name():316 · company_sector():320 · logo_url():324 · _seed():332
- L337 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():349 · _synth():361
- L384 Düşük seviye çekiciler: _clean_ohlc():386 · _split_batch():406 · _download():433 · _batch_short():447 · _batch_long():452 · _split_map():456 · get_history_max():467 · get_history():483 · get_ohlc():502 · _synth_intraday():514 · get_intraday():545 · add_emas():564
- L573 Fiyat özetleri (toplu): _ts_in():585 · us_hours():595 · _prev_session():613 · _et_min_de():623 · ext_window():630 · live_window():648 · live_merge():664 · us_regular_open():691 · ext_eligible():698 · market_phase():707 · _ext_phase_of():726 · _batch_ext():746 · _batch_ext5():753 · _ext_pick():759 · get_ext_quotes():831 · _ext_raw():865 · get_ext():883 · live_detail():904 · get_quotes():913 · _batch_live():946 · get_live_quotes():950 · get_quote():976 · _mock_index_item():987 · get_index_summary():996
- L1015 Şirket / sembol detayı: _fi_get():1017 · _ts():1033 · _type_desc():1046 · _real_detail():1053 · _mock_detail():1127 · get_company_detail():1160
- L1173 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1182 · _age():1187 · _thumb_url():1198 · _parse_news_item():1209 · get_company_news():1244 · get_watchlist_news():1260 · _search_news():1274 · _top_score():1309 · _top_pick():1317 · get_forex_news():1337
- L1384 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1406 · _calendar_all():1411 · _cal_tokens():1488 · cal_num():1495 · cal_eval():1508 · _tv_fmt():1522 · _tv_calendar():1537 · _attach_actuals():1572 · get_calendar_rows():1611
- L1660 Makro şerit, pariteler: _series_or_synth():1662 · get_macro_strip():1670 · fx_all():1692 · fx_pairs():1696 · fx_pair_for_symbol():1700 · fx_symbol():1705 · fx_meta():1709 · get_fx_list():1716 · get_fx_history():1728
- L1736 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1738 · get_sector_performance():1742 · get_sector_month_perf():1749 · get_sector_constituents():1764
- L1779 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():1782 · get_earnings_map():1801 · earnings_days():1821
- L1833 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():1835 · _fallback_movers():1848 · get_top_movers():1855 · get_top_losers():1867 · _mv_queries():1894 · _mv_screen():1917 · _mv_trending():1937 · mv_region():1953 · _mv_row():1963 · _mv_fill_ext():1992 · _mv_mock_pool():2043 · get_mover_pool():2061 · mv_default_session():2091 · mv_live():2098 · rank_movers():2117 · get_movers():2148
- L2160 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2167
- L2174 Yaklaşan IPO'lar: _mock_ipos():2176 · get_upcoming_ipos():2190
- L2236 Fear & Greed (CNN): _fg_label():2238 · get_fear_greed():2252
- L2274 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2277
- L2318 Sembol arama (yerel + Yahoo Search): _local_type():2324 · search_symbols():2339
- L2369 Teşhis: get_data_health():2372 · _num_money():2401 · _nasdaq_screener():2417 · _snapshot_fallback():2432 · get_market_snapshot():2452 · get_daily_batch():2484 · get_intraday_batch():2505 · _rss_fetch():2534 · _rss_to_items():2566 · _yahoo_rss():2595 · _google_rss():2604 · _dedupe_news():2612
- L2623 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2625 · get_statements():2641 · _fiscal_year0():2660 · _pct_val():2673 · get_analyst():2681 · get_dividends():2846 · get_risk_free():2859 · peer_group():2873 · is_cyclical_industry():2881 · peer_universe():2886 · peer_source():2912 · get_peers():2926 · usd_rate():2959 · _okv():2996 · _info_safe():3004 · _px_for():3025 · _snap_cap():3042 · _val_from_info():3054 · _val_fill():3096 · get_valuation():3176 · _val_alt():3213 · get_valuations():3254 · sec_ua():3304 · sec_status():3308 · _sec_down():3313 · _sec_get():3319 · sec_pack():3343 · sec_unpack():3350 · _sec_mirror():3358 · sec_mirror():3370 · _sec_cik_map():3379 · sec_cik():3394 · _sec_filings():3404 · _local():3421 · sec_parse_instance():3425 · sec_parse_labels():3465 · _humanize():3499 · _sec_label():3511 · _days():3522 · sec_revenue_breakdown():3529 · sec_kpis():3600 · _sec_folder():3664 · _sec_filing_data():3669 · get_revenue_breakdown():3696 · _rev_breakdown_direct():3715
- L3767 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():3770
- L3870 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():3873 · _sec_instant_series():4010 · _sec_periods():4058 · get_sec_quarterly():4072 · _sec_facts_pack():4103 · get_av_quarterly():4171 · get_yf_quarterly_fin():4214 · _f_or_none():4268 · us_today():4273 · _nasdaq_earn_day():4277 · _finnhub_earn():4318 · earnings_week_start():4340 · get_earnings_week():4350 · _earn_scan():4369 · _yf_earn_dates():4381 · earnings_verdict():4403 · _earnings_info():4413 · get_earnings_info():4550 · uw_token():4590 · uw_status():4594 · _uw_get():4598 · get_uw_darkpool():4623 · text_sentiment():4717 · _mentions():4740 · _reddit_token():4757 · _reddit_posts():4774 · get_reddit_trending():4812 · _stocktwits():4836 · x_token():4865 · _gate_ok():4874 · _gate_fail():4879 · _gate_ok_reset():4886 · _gate_msg():4890 · _x_posts():4898 · finnhub_key():4933 · _finnhub_social():4937 · _score_posts():4989 · sentiment_label():5011 · hype_level():5017 · _social_sentiment():5032 · get_sentiment():5132 · sentiment_reset():5150 · news_text_score():5226 · news_type():5240 · _nitem():5252 · alphavantage_key():5264 · brave_key():5268 · _rss_news():5272 · _gated():5288 · _news_google():5306 · _news_yahoo():5312 · _news_sa():5317 · _news_nasdaq():5322 · _news_finnhub():5326 · _news_av():5347 · _brave_get():5381 · _brave_ts():5386 · _news_brave():5402 · _x_web():5418 · _sec_8k():5442 · get_wsb_top():5488 · get_stocktwits_trending():5507 · _news_scan():5526 · _news_pulse():5569 · get_news_pulse():5613 · _rate_score():5632 · hype_index():5637 · overall_sentiment():5710 · get_market_pulse():5725 · market_pulse_reset():5744 · _sec_ttm():5762 · _sec_annual():5802 · get_latest_basis():5816
- L5880 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():5925 · _finra_sym():5942 · finra_rows():5946 · _finra_si():5964 · get_share_profile():5994 · si_settlements():6043 · _mock_si():6058 · get_short_interest():6075 · si_schedule():6108
- L6121 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6126 · _mock_vix_bars():6145 · get_vix():6164

## chart.py — 2.661 Zeilen · CHART_VERSION 5.28 · UI_VERSION 5.28
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():834 · _list_version():842 · list_versions():847 · _list_component():859 · list_available():887 · sortable_list():891 · _macro_html():1051 · _macro_version():1058 · macro_versions():1063 · _macro_component():1076
- L1108 v5.12 — Browser-Sicherung (localStorage): _vault_component():1150 · vault():1164
- L1179 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():1893 · semis_html():1898 · si_html():1903 · _ms_lt():1909 · _lt_ser():1917 · vix_data():1922 · vix_html():1969 · econ_html():2515 · macro_available():2587 · macro_map():2591 · render_chart():2601 · check_alerts():2625 · alert_text():2659

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.28
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 930 Zeilen · ECON_VERSION 5.28
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():84 · _now():172 · _num():176 · _rnd():186 · _headers():190 · _get():195 · _post():206 · _note():223 · _get_retry():227 · set_keys():238 · _mdate():250 · _period_to_date():254 · _sdmx_rows():263 · _series():275 · parse_oecd():284 · fetch_oecd():319 · parse_bls():353 · parse_dbnomics():378 · fetch_bls():398 · parse_bea():426 · fetch_bea():453 · parse_gh():475 · fetch_gh():495 · _wb_rows():515 · parse_wb_latest():523 · parse_wb_gold():538 · fetch_wb():561 · fetch_ecb():579 · _gidx():601 · transform():605 · encode():627 · resolve():639 · _cinfo():672 · _g20():677 · xbars():681 · meta():721 · build_payload():726 · _snap_path():767 · load_snapshot():771 · save_snapshot():780 · _usable():792 · refresh():796 · _set_snap():838 · _bg_refresh():844 · start_refresh():857 · _due():867 · get_econ():880 · is_loading():922 · reset_cache():927

## worker.py — 150 Zeilen · WORKER_VERSION 5.28
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 184 Zeilen · BROKER_VERSION 5.28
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

