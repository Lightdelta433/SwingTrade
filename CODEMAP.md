# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 13.585 Zeilen · APP_VERSION 5.51
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():78 · _reload_lock():85 · _stale_opt():90
- L131 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():133 · _boot_config():146 · _monitor_boot():180
- L188 Tasarım sabitleri
- L236 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():241 · _light_fig():253 · _time_x():267 · _smooth_pan():285 · plot():305 · picked_x():318 · table():333 · button():337 · toggle():341 · lmap():368 · H():373
- L382 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():388 · _qp():441 · _pl_v514():465 · _profile_of_session():483 · _profile_load():514 · _save_state():554 · link():649 · _consume():655 · anchor():676 · reorder_merge():684 · apply_move():696 · move_item():717
- L779 Biçim yardımcıları: safe_url():781 · esc():786 · tr():791 · pct():801 · chg():811 · ext_html():822 · ext_text():828 · ext_row():833 · px_when():838 · pdec():852 · money():862 · big():870 · col():883 · _av_ini():890 · avatar():895 · svg_spark():919 · src_chip():934 · badge():942 · seg():946 · step_head():971
- L977 Stil
- L2071 Grafikler: _layout():2073 · _rangebreaks():2083 · handle_chart_event():2113 · apply_pending_tf():2141 · render_big_chart():2150 · candle_label():2179 · price_chart():2187 · compute_tech():2220 · gauge():2246 · pivots():2261
- L2270 Üst bar + arama: render_search():2298 · theme_vars():2426 · theme_css():2440 · panel():2458 · notes_body():2464 · _notify_save():2496 · notify_settings():2511 · notify_pull():2601 · _pulse_live_impl():2638 · _tail_open():2660 · _chart_tail_body():2675 · account_body():2698 · render_sidebar():2749 · render_header():2776 · health_panel():2802
- L2819 BÖLÜM: PİYASALAR: range_controls():2821 · period_stats():2836
- L2851 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():2857 · _est_snapshot():2864 · earnings_card():2872 · _ecal_item():2975 · _ecal_slot():3006 · render_earnings_week():3018 · _next_earn_txt():3085 · render_chart_panel():3099 · grade_color():3189 · _grade_cached():3203 · _toggle_ind():3207 · render_tech():3212 · render_sr():3304 · news_link():3337 · news_rows():3346
- L3369 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3371 · list_event():3387 · _wl_set():3398 · watch_list_ui():3407 · _wl_resolve():3444 · _wl_pick():3467 · _wl_label():3483 · render_watchlist_compact():3488 · squarify():3538 · html_treemap():3581 · heat_color():3603 · render_sector_block():3608 · render_sector_map():3626 · _mv_cap_txt():3660 · _ipo_clean():3670 · _ipo_watch():3697 · render_movers():3714 · _toggle_wc():3799 · _world_clock_body():3804 · render_world_clock_block():3824 · _macro_fallback():3845 · _macro_section():3863 · _econ_section():3905 · _econ_mp():3928 · _econ_render():3935 · _econ_poll_impl():3952 · render_piyasalar():3976
- L4050 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():4052 · value_bundle():4109 · vp_state():4219 · vp_kwargs():4300 · build_path():4330 · _vg_changed():4343 · _vg_reset():4359 · render_basis():4369 · value_cfg():4401 · _model_kwargs():4508 · fin_bar_chart():4512 · rgba():4530 · _clean():4538 · bar_fig():4542 · line_fig():4573 · eps_proj_fig():4593 · _scatter_pts():4623 · peer_scatter():4636 · fair_path_chart():4672 · quarter_bar_fig():4754 · _src_badge():4780 · render_quarters():4792 · _cell():4897 · _nm():4919 · _vmark():4924 · render_value():4935 · render_value_head():4972 · _qv():5055
- L5067 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():5078 · quarters_fig():5084 · _fy_tag():5138 · render_fund_quarters():5143 · _quarter_table():5202 · render_analyst_panel():5260 · _an_rating():5286 · _an_gauge():5294 · _an_chip():5318 · _an_cards():5325
- L5435 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():5466 · _fd_close():5470 · _fd_year_cb():5480 · _fd_cat_cb():5490 · _fd_chg():5496 · fd_fig():5508 · render_fund_drill():5555 · render_value_fundamentals():5705 · _sc_chg():5770 · _fund_rest():5776 · fmt_count():5831 · _fy_label():5844 · render_revenue_mix():5851
- L5947 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():5952 · _ms():5965 · _rnd():5973 · render_lt_semis():5981 · _si_options():6010 · _si_label():6020 · _si_fmt_sh():6025 · si_data():6033 · render_lt_short():6061 · render_lt_vix():6124 · _quote_box():6138 · render_lt_quote():6146 · render_longterm():6156
- L6220 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():6223 · get_regime():6236 · _flt_reset():6247 · cond_editor():6256 · render_filter_editor():6281
- L6312 kayıtlı filtreler: flt_snapshot():6313 · apply_pending_filter():6320 · render_saved_filters():6340 · _seed_journal():6401 · opp_chart():6414
- L6434 YAPAY ZEKA TRADE FIRSATLARI: _pl():6454 · _plf():6458 · st_overlay():6463 · _bar_date():6545 · render_flow_box():6552 · _sbar():6629 · render_market_pulse():6635 · render_sentiment_box():6708 · _pulse_section():6818 · strat_legend():6828 · render_st_focus():6850 · state_style():6928 · ai_token():6945 · run_ai_scan():6952 · run_strat_scan():7025 · run_ichi_scan():7057 · ai_chart():7093 · push_notes():7120 · strat_steps_html():7161 · conf_checks_html():7172 · render_ai_opps():7197 · _live_pc():7391 · _side_chip():7399 · _side_cell():7410 · render_ai_detail():7415
- L7508 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():7519 · toast_later():7524 · flush_toasts():7529 · orders_check():7534 · _demo_sig():7550 · _orders_live_impl():7559 · demo_state():7586 · demo_resolve():7596 · demo_order():7616 · demo_limit():7669 · _log_col():7681 · _demo_actions():7687 · alloc_html():7753 · bot_profit_fig():7770 · _bot_when():7794 · _bots_body():7801 · render_bots_section():7946 · render_demo():7958 · px_step():7968 · result_line():7982 · sltp_inputs():7993 · _next_tp():8053 · orders_editor():8059 · _acct_opt():8105 · _demo_acc_cb():8109 · render_demo_accounts():8116 · _demo_create_form():8144 · _demo_manage():8171 · rc_resolve():8244 · rc_options():8263 · _san():8272 · _is_frac():8276 · risk_size():8281 · render_risk_calc():8304 · breach_html():8421 · _guard_keys():8437 · _guard_cb():8442 · pl_b():8455 · render_risk_panel():8468 · render_pending():8557 · _render_demo_body():8633
- L8967 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():8973 · div_settings_ui():8984 · div_guide_html():9039 · div_breakdown_html():9056 · _yf_period():9091
- L9097 Pair Lab: pl_cfg():9104 · pl_pairs():9111 · run_pair_lab():9124 · run_pair_detail():9151 · _pl_token():9163 · _pl_run_cb():9167 · _pl_to_bot_cb():9174 · _pl_kpi_row():9181 · render_pair_lab():9202 · render_pair_detail():9350
- L9428 Momentum rotation: ro_cfg():9433 · ro_universe():9442 · run_rotation():9449 · _ro_to_bot_cb():9466 · render_rotation():9471 · _worker_chip():9615 · _bot_uni_txt():9627 · _bot_size_txt():9634 · _bot_extra_html():9642 · _bot_auto_name():9700 · _bot_size_box():9711 · _flt_card():9719 · render_bot_form():9734 · _bot_form_special():9834 · _bot_add():9904 · render_short():9915 · render_own_filter():9937 · render_journal():10135
- L10190 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():10195 · _bt_quick_pick():10204 · _data_token():10210 · bt_cfg():10218 · _bt_xmin():10236 · _bt_reset():10242 · _bt_load():10252 · run_backtest():10285 · _bt_custom_rules():10306 · _bt_strategy_rules():10380 · _bt_strat_cb():10492 · _ichi_preset_cb():10499 · _bt_settings():10514 · _kpi():10573 · _bt_results():10578 · render_backtest():10822
- L10860 BÖLÜM: FOREX & HABERLER: _cal_sync():10865 · _cal_set():10869 · cal_currency_picker():10875 · render_calendar():10901 · render_forex():10976
- L11110 AKIŞ
- L11113 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():11129 · _eb_wave():11263 · _entry_bg():11269 · _pw_norm():11306 · _pw_hash():11310 · _pw_check_raw():11316 · _pw_check():11327 · _same():11341 · _norm_email():11345 · _rec():11349 · _users_of():11355 · auth_store():11367 · auth_load():11398 · auth_user():11407 · _auth_write():11413 · auth_upsert():11433 · auth_remove():11455 · auth_save():11462 · owner_key():11467 · _temp_password():11475 · secrets_snippet():11479 · _auth_guard():11491 · _auth_locked():11496 · _auth_fail():11507 · _client_tag():11511 · auth_valid():11521 · is_owner():11542 · _sign_in():11546 · _auth_header():11604 · _auth_msg():11611 · _set_mode():11617 · _btn_link():11624 · _mask_email():11628 · _send_code():11633 · _where_hint():11654 · render_auth():11665 · _render_reset():11800 · _mail_temp_pw():11930 · users_admin():11944 · setup_status():11996 · imprint_html():12048 · render_footer():12087
- L12125 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():12130 · _vault_when():12134 · _vault_sum_txt():12142 · _vault_check():12148 · browser_vault():12183 · render_vault_prompt():12224 · storage_line_html():12259 · main():12398 · _mon():12442 · vtype_choice():12449 · checks_html():12468 · cycle_fig():12480 · yield_fig():12510 · debt_fig():12567 · timing_html():12585 · fair_value_html():12624 · _divst_live():12673 · _div_card():12701 · render_value_model():12716 · render_model_drivers():12843 · render_value_future():12923 · parse_peers():13192 · render_peer_editor():13201 · _quote_card():13241 · _is_fin():13265 · render_value_peers():13274 · render_value_cycle():13424 · render_value_quality():13530

## backend.py — 3.314 Zeilen · BACKEND_VERSION 5.51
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

## engine.py — 10.153 Zeilen · ENGINE_VERSION 5.51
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
- L3612 iskonto oranı: capm():3613 · wacc_calc():3619 · _shares():3628 · _method():3635 · blend():3645 · _year_end_price():3683
- L3698 1) döngüsel & emtia: normalized_earnings():3699 · pb_roe():3734 · zigzag():3766 · _fy_end():3799 · cycle_timing():3811
- L3950 2) defansif: dividend_stats():3951 · ddm_two_stage():4012 · _trend():4025 · _row_check():4034 · defensive_models():4038 · _bn():4131
- L4141 3) büyüme teknolojisi: target_margin_dcf():4142 · reverse_target_dcf():4164 · ev_sales_regression():4185 · growth_models():4211 · recurring_checks():4270
- L4289 4) sermaye yoğun & donanım: roic_series():4290 · eva_value():4298 · hist_ev_ebitda():4318 · capital_models():4327 · cyclical_checks():4431
- L4459 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4461 · vol_ratio():4506 · price_gaps():4517 · tf_kind():4558 · _ib_row():4567 · _slope_word():4571 · _ma_row():4579 · _rsi_row():4597 · _macd_row():4614 · _stoch_row():4632 · _boll_row():4648 · _dir_row():4673 · _adx_row():4688 · _vol_row():4701 · _atr_row():4717 · _wt_row():4729 · _nw_row():4745 · _zones_row():4761 · _div_row():4788 · _vwap_row():4803 · indicator_board():4830
- L4930 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():4935 · _spread():4940 · quarter_path():4962
- L5098 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5104 · fiscal_quarters():5113 · _med_d():5270 · hist_rev_drop():5275 · hist_cagr():5286 · driver_hist():5294 · driver_trough():5386 · driver_margin_defaults():5394 · driver_defaults():5406 · driver_path():5432 · driver_sensitivity():5627 · setup_geometry():5653 · order_blocks():5729 · volume_spikes():5818 · bot_cfg():5893 · bot_signal_ai():5914 · bot_signal_filter():5958 · bot_slot():5980 · pair_slot():5988 · bot_size():5995 · bot_manage():6016 · ichi_bot_params():6169 · ichi_market_params():6174 · ichi_market_name():6183 · strat_params():6195 · strat_info():6232
- L6391 Doppelter Donchian: donchian_series():6392 · donchian_sim():6418 · _vx_at():6441 · strat_donchian():6453
- L6507 Flagge nach starkem Anstieg: _flag_at():6508 · strat_flag():6546
- L6599 Ichimoku (v5.1): ichimoku_series():6600 · ichi_kumo_ages():6617 · ichi_fresh_trigger():6633 · ichi_grade():6648 · ichi_age_text():6660 · _ichi_ok():6672 · _ichi_trend_ok():6682 · _ichi_bounce():6694 · _ichi_weekly_masks():6707 · _ichi_rule_masks():6730 · _ichi_rule_note():6746 · _ichi_classic():6760 · _ichi_staged_flags():6826 · _ichi_staged():6839 · strat_ichimoku():6921 · ichi_status():6949 · kijun_stop():6984 · cloud_stop():7000
- L7024 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():7025 · wavetrend_series():7045 · _wt_cross_up():7056 · _wt_touch():7061 · _wt_sig_at():7065 · strat_wavetrend():7080
- L7124 plan, teyitler, skor: strat_plan():7125 · _weekly():7231 · _ck():7249 · check_15m():7258 · checks_score():7269 · strat_checks():7280 · _strat_score():7554 · strat_evaluate():7558 · strat_apply_15m():7588 · strat_summary():7600 · strat_fresh():7626 · bot_signal_strat():7638 · channel_stop():7710
- L7724 grafikte çizim: _steps():7725 · strategy_geometry():7735
- L7971 backtest: describe_strategy():7977 · _bt_ichi_staged():8024 · backtest_strategy():8149 · cmf():8394 · momentum():8403 · vw_macd():8408 · div_inds():8470 · div_ind_text():8476 · div_series():8487 · div_context():8521 · _div_at():8540 · div_scan():8609 · div_signal_at():8623 · div_pack():8643 · div_targets():8665 · _div_hit_rows():8679 · strat_divergence():8692 · div_many():8779 · div_ind_stats():8808 · pair_key():8928 · pair_parse():8932 · pair_cfg():8946 · eg_pvalue():8964 · _ols():8977 · adf_t():8987 · half_life():9007 · eg_test():9022 · _pair_idx():9036 · pair_frame():9045 · pair_zscore():9057 · pair_backtest():9087 · pair_verdict():9187 · pair_analyze():9218 · pair_rank_key():9252 · pair_signal_live():9261 · rot_cfg():9323 · rot_universe():9339 · rot_frame():9352 · rot_scores():9371 · rot_pick():9407 · _month_last():9424 · _rot_risk_on():9432 · rot_backtest():9442 · rot_rank():9533 · _first_ok():9581 · _clamp():9589 · _bitem():9593 · core_inputs():9598 · _mult():9687 · core_models():9702 · _in_band():9782 · merge_methods():9786 · value_label():9808
- L9820 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():9863 · yoy_weekly():9874 · _nearest():9897 · si_frame():9908 · si_kpis():9965 · _ts_naive():10001 · _split_factor():10006 · si_split_adjust():10015 · _anchor_curve():10058 · si_fill():10070

## mock_data.py — 6.558 Zeilen · DATA_VERSION 5.51
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():78 · _pmap():103 · _num():112 · _g():120
- L129 Sembol evreni: _build_names():294 · company_name():318 · company_sector():322 · logo_url():326 · logo_state():341 · _logo_probe():349 · logo_check():368 · _logo_pool():384 · _seed():392
- L397 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():409 · _synth():421
- L444 Düşük seviye çekiciler: _clean_ohlc():446 · _split_batch():466 · _download():493 · _batch_short():507 · _batch_long():512 · _split_map():516 · _div_map():526 · get_history_max():539 · get_history():556 · get_ohlc():575 · _synth_intraday():587 · get_intraday():618 · get_live_tail():646 · add_emas():686
- L695 Fiyat özetleri (toplu): _ts_in():707 · us_hours():717 · _prev_session():735 · _et_min_de():745 · ext_window():752 · live_window():770 · live_merge():786 · us_regular_open():813 · ext_eligible():820 · market_phase():829 · _ext_phase_of():848 · _batch_ext():868 · _batch_ext5():875 · _ext_pick():881 · get_ext_quotes():953 · _ext_raw():987 · get_ext():1005 · live_detail():1026 · get_quotes():1035 · _batch_live():1068 · get_live_quotes():1072 · get_quote():1098 · _mock_index_item():1109 · get_index_summary():1118
- L1137 Şirket / sembol detayı: _fi_get():1139 · _ts():1155 · _type_desc():1168 · _real_detail():1175 · _mock_detail():1249 · get_company_detail():1282
- L1295 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1304 · _age():1309 · _thumb_url():1320 · _parse_news_item():1331 · get_company_news():1366 · get_watchlist_news():1382 · _search_news():1396 · _top_score():1431 · _top_pick():1439 · get_forex_news():1459
- L1506 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1528 · _calendar_all():1533 · _cal_tokens():1610 · cal_num():1617 · cal_eval():1630 · _tv_fmt():1644 · _tv_calendar():1659 · _attach_actuals():1694 · get_calendar_rows():1733
- L1782 Makro şerit, pariteler: _series_or_synth():1784 · get_macro_strip():1792 · fx_all():1814 · fx_pairs():1818 · fx_pair_for_symbol():1822 · fx_symbol():1827 · fx_meta():1831 · get_fx_list():1838 · get_fx_history():1850
- L1858 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1860 · get_sector_performance():1864 · get_sector_month_perf():1871 · get_sector_constituents():1886
- L1901 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():1904 · get_earnings_map():1923 · earnings_days():1943
- L1955 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():1957 · _fallback_movers():1970 · get_top_movers():1977 · get_top_losers():1989 · _mv_queries():2016 · _mv_screen():2039 · _mv_trending():2059 · mv_region():2075 · _mv_row():2085 · _mv_fill_ext():2114 · _mv_mock_pool():2165 · get_mover_pool():2183 · mv_default_session():2213 · mv_live():2220 · rank_movers():2239 · get_movers():2270
- L2282 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2289
- L2296 Yaklaşan IPO'lar: _mock_ipos():2298 · get_upcoming_ipos():2312
- L2389 Fear & Greed (CNN): _fg_label():2391 · get_fear_greed():2410
- L2432 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2435
- L2493 Sembol arama (yerel + Yahoo Search): _local_type():2499 · search_symbols():2514
- L2544 Teşhis: get_data_health():2547 · _num_money():2576 · _nasdaq_screener():2592 · _snapshot_fallback():2607 · get_market_snapshot():2627 · get_daily_batch():2659 · get_intraday_batch():2680 · _rss_fetch():2709 · _rss_to_items():2741 · _yahoo_rss():2770 · _google_rss():2779 · _dedupe_news():2787
- L2798 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2800 · get_statements():2816 · _fiscal_year0():2835 · _pct_val():2848 · get_analyst():2856 · get_dividends():3021 · _div_disk():3071 · _yh_chart_month():3102 · get_yield_px():3130 · get_risk_free():3159 · peer_group():3173 · is_cyclical_industry():3181 · peer_universe():3186 · peer_source():3212 · get_peers():3226 · usd_rate():3259 · _okv():3296 · _info_safe():3304 · _px_for():3325 · _snap_cap():3342 · _val_from_info():3354 · _val_fill():3399 · get_valuation():3484 · _val_alt():3523 · _val_empty():3575 · _val_disk():3580 · peer_refill():3603 · get_valuations():3632 · sec_ua():3682 · sec_status():3686 · _sec_down():3691 · _sec_get():3697 · sec_pack():3721 · sec_unpack():3728 · _sec_mirror():3736 · sec_mirror():3748 · _sec_cik_map():3757 · sec_cik():3772 · _sec_filings():3782 · _local():3799 · sec_parse_instance():3803 · sec_parse_labels():3843 · _humanize():3877 · _sec_label():3889 · _days():3900 · sec_revenue_breakdown():3907 · sec_kpis():3978 · _sec_folder():4042 · _sec_filing_data():4047 · get_revenue_breakdown():4074 · _rev_breakdown_direct():4093
- L4145 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():4148
- L4248 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():4251 · _sec_instant_series():4389 · _sec_periods():4437 · get_sec_quarterly():4451 · _sec_facts_pack():4482 · get_av_quarterly():4550 · get_yf_quarterly_fin():4593 · _f_or_none():4647 · us_today():4652 · _nasdaq_earn_day():4656 · _finnhub_earn():4697 · earnings_week_start():4719 · get_earnings_week():4729 · _earn_scan():4748 · _yf_earn_dates():4760 · earnings_verdict():4782 · _earnings_info():4792 · get_earnings_info():4929 · uw_token():4969 · uw_status():4973 · _uw_get():4977 · get_uw_darkpool():5002 · text_sentiment():5096 · _mentions():5119 · _reddit_token():5136 · _reddit_posts():5153 · get_reddit_trending():5191 · _stocktwits():5215 · x_token():5244 · _gate_ok():5253 · _gate_fail():5258 · _gate_ok_reset():5265 · _gate_msg():5269 · _x_posts():5277 · finnhub_key():5312 · _finnhub_social():5316 · _score_posts():5368 · sentiment_label():5390 · hype_level():5396 · _social_sentiment():5411 · get_sentiment():5511 · sentiment_reset():5529 · news_text_score():5605 · news_type():5619 · _nitem():5631 · alphavantage_key():5643 · brave_key():5647 · _rss_news():5651 · _gated():5667 · _news_google():5685 · _news_yahoo():5691 · _news_sa():5696 · _news_nasdaq():5701 · _news_finnhub():5705 · _news_av():5726 · _brave_get():5760 · _brave_ts():5765 · _news_brave():5781 · _x_web():5797 · _sec_8k():5821 · get_wsb_top():5867 · get_stocktwits_trending():5886 · _news_scan():5905 · _news_pulse():5948 · get_news_pulse():5992 · _rate_score():6011 · hype_index():6016 · overall_sentiment():6089 · get_market_pulse():6104 · market_pulse_reset():6123 · _sec_ttm():6141 · _sec_annual():6181 · get_latest_basis():6195
- L6262 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():6307 · _finra_sym():6324 · finra_rows():6328 · _finra_si():6346 · get_share_profile():6376 · si_settlements():6425 · _mock_si():6440 · get_short_interest():6457 · si_schedule():6490
- L6503 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6508 · _mock_vix_bars():6527 · get_vix():6546

## chart.py — 3.488 Zeilen · CHART_VERSION 5.51 · UI_VERSION 5.51
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():850 · _list_version():858 · list_versions():863 · _list_component():875 · list_available():903 · sortable_list():907 · _macro_html():1067 · _macro_version():1074 · macro_versions():1079 · _macro_component():1092
- L1124 v5.12 — Browser-Sicherung (localStorage): _vault_component():1166 · vault():1180
- L1195 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1786 · world_clock():1800
- L1818 v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr): _radar_component():1920 · session_radar():1934
- L1946 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():2660 · semis_html():2665 · si_html():2670 · _ms_lt():2676 · _lt_ser():2684 · vix_data():2689 · vix_html():2736 · econ_html():3334 · _nokbd_sel():3407 · macro_available():3414 · macro_map():3418 · render_chart():3428 · check_alerts():3452 · alert_text():3486

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.51
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.116 Zeilen · ECON_VERSION 5.51
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():91 · _rec():102 · _now():243 · _num():247 · _rnd():257 · _headers():261 · _get():266 · _post():277 · _note():294 · _get_retry():298 · set_keys():309 · _mdate():321 · _period_to_date():325 · _sdmx_rows():337 · _series():349 · _is_quarterly():355 · parse_oecd():367 · fetch_oecd():402 · parse_oecd_q():443 · parse_bls():482 · parse_dbnomics():507 · fetch_bls():527 · parse_bea():555 · fetch_bea():582 · parse_gh():604 · fetch_gh():626 · _wb_rows():646 · parse_wb_latest():654 · parse_wb_gold():669 · fetch_wb():692 · fetch_ecb():710 · _gidx():732 · _qidx():736 · transform():740 · encode():764 · _raw_of():776 · resolve():797 · _cinfo():825 · _g20():830 · xbars():834 · _qlab():874 · heat():878 · meta():903 · build_payload():908 · _snap_path():953 · load_snapshot():957 · save_snapshot():966 · _usable():978 · refresh():982 · _set_snap():1024 · _bg_refresh():1030 · start_refresh():1043 · _due():1053 · get_econ():1066 · is_loading():1108 · reset_cache():1113

## worker.py — 150 Zeilen · WORKER_VERSION 5.51
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 184 Zeilen · BROKER_VERSION 5.51
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · install():177

## backtest_app.py — 898 Zeilen
Backtest Lab — eigene Streamlit-App (Oberfläche); Rechnen in btlab/
- L1 Anfang: _btlab_hot_reload():27
- L125 Speicher, Daten, Zugang: _secret():126 · get_store():136 · _store_for():143 · _pending_local():150 · local_copy_box():161 · _yahoo():182 · CachedYahoo [class]:186 · get_source():196 · _intraday():204 · CachedIntraday [class]:209 · get_intraday():232 · gate():239
- L253 Formatierung: fmt():254 · cls():266 · badge():276
- L282 Formular: _opt():283 · _decimals():290 · group_inputs():295 · form():320 · _load_rec_cached():441 · load_rec():446 · ledger_df():452
- L460 Ergebnisse: metrics_table():461 · equity_chart():488 · dd_chart():500 · regime_tables():514 · trade_log():564 · hold_tab():585 · _chart_payload():639 · chart_tab():643 · model_note():671 · show_result():696 · run_now():791 · intro():808 · history_view():827 · run_picker():845 · main():872

## btlab/config.py — 619 Zeilen
Backtest Lab: Einstellungen, Optionen, Ein-Änderung-Regel (diff)
- L1 Anfang: _c():43 · _n():48 · _i():53
- L57 strateji parametreleri (engine sınırlarıyla aynı)
- L164 filtreler
- L231 çıkışlar: strat_label():343 · spec_of():347 · field():351 · is_crypto():361 · visible():369 · _cast():388 · _num():404 · norm_group():412 · _compat():432 · default_cfg():464 · normalize():474 · clean_tickers():498 · flatten():507 · diff():520 · primary():531 · describe():551 · nice_key():559 · fmt_num():565 · nice_val():572 · cfg_hash():590 · _active():595 · summary():608

## btlab/universe.py — 193 Zeilen
Backtest Lab: Universen (S&P 500 / Nasdaq-100 historisch, Russell 2000, Krypto, eigene Liste)
- L1 Anfang: yahoo_sym():39 · _get():43 · _flat_cols():50 · parse_constituents():56 · parse_changes():63 · reconstruct():82 · is_member():97 · parse_iwm():107 · _cached():121 · resolve():130 · _done():188

## btlab/data.py — 298 Zeilen
Backtest Lab: Kursdaten (Yahoo / Pickle), Fingerabdruck
- L1 Anfang: clean():16 · PickleSource [class]:37 · YahooSource [class]:69
- L108 v1.6: gün içi mumlar (kripto): clean_intraday():117 · IntradaySource [class]:137 · PickleIntraday [class]:255 · fingerprint():277 · calendar():286 · realized_vol():295

## btlab/strategies.py — 498 Zeilen
Backtest Lab: Signale 1:1 aus engine.py (Gen.at), Pattern breakout (AIGen)
- L1 Anfang: timeframe():27 · variants():35 · strat_params():44 · make():80 · _Base [class]:86 · Gen [class]:138 · AIGen [class]:397 · ichimoku_tv():450 · tv_tag():465 · asof_true():469 · plan():477

## btlab/exits.py — 403 Zeilen
Backtest Lab: Ausstiegsmotor (Strategie-Standard + Stop / Ziel / Trailing / Zeit)
- L1 Anfang: _ok():29 · simulate():33 · _cloud_shown():289 · _cloud_stop_name():312 · _g():335 · _trail_name():342 · why_text():368

## btlab/filters.py — 195 Zeilen
Backtest Lab: Marktregime (nur Vergangenheitsdaten) und Einstiegsfilter
- L1 Anfang: hysteresis():16 · Market [class]:33 · allow():128 · vol_scale():188

## btlab/sim.py — 600 Zeilen
Backtest Lab: ein Lauf (Universum → Daten → Signale → Filter → Ausstieg → Kennzahlen → Regime)
- L1 Anfang: _gen():35 · warm_bars():52 · mday():59 · _sig_daily():64 · _noop():70 · run():74 · _intra_warn():320 · _realized_vol():337 · _sizing_run():343 · _side_kpis():351 · _mark_taken():363 · _vol_at():369 · _rank_inputs():376 · _rank_cv():382 · _when():394 · _trade():398 · trades_frame():519 · _checks():526 · _warnings():555 · _seal():567 · verdict():579

## btlab/metrics.py — 423 Zeilen
Backtest Lab: Kennzahlen, Portfoliomodell, Deflated Sharpe
- L1 Anfang: norm_cdf():23 · norm_ppf():27 · _live():55 · _gross():62 · daily_book():74 · _unit_path():124 · _num():152 · rank_day():160 · risk_returns():185 · _ret_path():241 · vol_returns():270 · side_returns():332 · returns():351 · kpis():356 · exposure():390 · deflated_sharpe():409

## btlab/regime.py — 232 Zeilen
Backtest Lab: Regime-Analyse, Ex-post-Bärenphasen, Vorschläge (je eine Änderung)
- L1 Anfang: expost_phases():20 · detection_lag():51 · _pf():65 · matrix():70 · gap_stats():94 · _row():111 · suggestions():118 · bull_bear_table():221

## btlab/checks.py — 171 Zeilen
Backtest Lab: Lookahead-Test (abgeschnittene Daten), Ausführung, Daten, Stichprobe
- L1 Anfang: _same():19 · lookahead_signals():32 · _brief():62 · lookahead_market():69 · execution():99 · data_quality():140 · sample_size():155 · market_builder():162

## btlab/chartdata.py — 474 Zeilen
Backtest Lab: Trade-Chart-Daten (Indikatoren, Filterstreifen, Trades, Stop-Verlauf) → assets/
- L1 Anfang: _fin():31 · _r():38 · _s():42 · _Win [class]:47 · _labels():77 · _stock_state():84 · _decimals():95 · _indicators():100 · _shapes():212 · _bar_ts():246 · build():253 · chart_height():456 · html():461 · frame_height():471

## btlab/store.py — 396 Zeilen
Backtest Lab: Speicher (lokal / GitHub btlab/), ledger.csv, LAB_NOTES.md
- L1 Anfang: _jsonable():30 · ledger_row():47 · _csv():68 · _dev_only():72 · hold_bytes():79 · hold_load():89 · _Base [class]:97 · LocalStore [class]:189 · GitHubStore [class]:217 · pending_runs():288 · copy_runs():295 · _f():329 · _num():341 · hold_txt():349 · _effect():358 · notes():368

## btlab/cli.py — 144 Zeilen
Backtest Lab: Kommandozeile für Claude
- L1 Anfang: _store():24 · _set():38 · main():53

