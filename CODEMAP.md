# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 13.259 Zeilen · APP_VERSION 5.44
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():77 · _reload_lock():84 · _stale_opt():89
- L130 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():132 · _boot_config():145 · _monitor_boot():179
- L187 Tasarım sabitleri
- L235 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():240 · _light_fig():252 · _time_x():266 · _smooth_pan():284 · plot():304 · picked_x():317 · table():332 · button():336 · toggle():340 · lmap():367 · H():372
- L381 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():387 · _qp():440 · _pl_v514():464 · _profile_of_session():482 · _profile_load():513 · _save_state():553 · link():648 · _consume():654 · anchor():675 · reorder_merge():682 · apply_move():694 · move_item():715
- L777 Biçim yardımcıları: safe_url():779 · esc():784 · tr():789 · pct():799 · chg():809 · ext_html():820 · ext_text():826 · ext_row():831 · px_when():836 · pdec():850 · money():860 · big():868 · col():881 · _av_ini():888 · avatar():893 · svg_spark():917 · src_chip():932 · badge():940 · seg():944 · step_head():969
- L975 Stil
- L2050 Grafikler: _layout():2052 · _rangebreaks():2062 · handle_chart_event():2092 · apply_pending_tf():2120 · render_big_chart():2129 · candle_label():2158 · price_chart():2166 · compute_tech():2199 · gauge():2225 · pivots():2240
- L2249 Üst bar + arama: render_search():2277 · theme_vars():2405 · theme_css():2419 · panel():2437 · notes_body():2443 · _notify_save():2475 · notify_settings():2490 · notify_pull():2580 · _pulse_live_impl():2617 · account_body():2630 · render_sidebar():2681 · render_header():2708 · health_panel():2734
- L2751 BÖLÜM: PİYASALAR: range_controls():2753 · period_stats():2768
- L2783 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():2789 · _est_snapshot():2796 · earnings_card():2804 · _ecal_item():2907 · _ecal_slot():2938 · render_earnings_week():2950 · _next_earn_txt():3017 · render_chart_panel():3031 · grade_color():3118 · _grade_cached():3132 · _toggle_ind():3136 · render_tech():3141 · render_sr():3233 · news_link():3266 · news_rows():3275
- L3298 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3300 · list_event():3316 · _wl_set():3327 · watch_list_ui():3336 · _wl_resolve():3373 · _wl_pick():3396 · _wl_label():3412 · render_watchlist_compact():3417 · squarify():3467 · html_treemap():3510 · heat_color():3532 · render_sector_block():3537 · render_sector_map():3555 · _mv_cap_txt():3589 · _demo_bots_html():3595 · _ipo_watch():3630 · _mv_add():3647 · _mv_inspect():3654 · render_movers():3692 · _toggle_wc():3779 · _world_clock_body():3784 · render_world_clock_block():3804 · _macro_fallback():3825 · _macro_section():3843 · _econ_section():3885 · _econ_mp():3908 · _econ_render():3915 · _econ_poll_impl():3932 · render_piyasalar():3956
- L4027 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():4029 · value_bundle():4086 · vp_state():4196 · vp_kwargs():4277 · build_path():4307 · _vg_changed():4320 · _vg_reset():4336 · render_basis():4346 · value_cfg():4378 · _model_kwargs():4485 · fin_bar_chart():4489 · rgba():4507 · _clean():4515 · bar_fig():4519 · line_fig():4550 · eps_proj_fig():4570 · _scatter_pts():4600 · peer_scatter():4613 · fair_path_chart():4649 · quarter_bar_fig():4731 · _src_badge():4757 · render_quarters():4769 · _cell():4874 · _nm():4894 · _vmark():4899 · render_value():4910 · render_value_head():4947 · _qv():5016
- L5028 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():5039 · quarters_fig():5045 · _fy_tag():5099 · render_fund_quarters():5104 · _quarter_table():5163 · render_analyst_panel():5221 · _an_rating():5247 · _an_gauge():5255 · _an_chip():5279 · _an_cards():5286
- L5396 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():5427 · _fd_close():5431 · _fd_year_cb():5441 · _fd_cat_cb():5451 · _fd_chg():5457 · fd_fig():5469 · render_fund_drill():5516 · render_value_fundamentals():5666 · _sc_chg():5731 · _fund_rest():5737 · fmt_count():5782 · _fy_label():5795 · render_revenue_mix():5802
- L5896 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():5901 · _ms():5914 · _rnd():5922 · render_lt_semis():5930 · _si_options():5959 · _si_label():5969 · _si_fmt_sh():5974 · si_data():5982 · render_lt_short():6010 · render_lt_vix():6073 · _quote_box():6087 · render_lt_quote():6095 · render_longterm():6105
- L6160 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():6163 · get_regime():6176 · _flt_reset():6187 · cond_editor():6196 · render_filter_editor():6221
- L6252 kayıtlı filtreler: flt_snapshot():6253 · apply_pending_filter():6260 · render_saved_filters():6280 · _seed_journal():6341 · opp_chart():6354
- L6374 YAPAY ZEKA TRADE FIRSATLARI: _pl():6394 · _plf():6398 · st_overlay():6403 · _bar_date():6485 · render_flow_box():6492 · _sbar():6569 · render_market_pulse():6575 · render_sentiment_box():6648 · _pulse_section():6758 · strat_legend():6768 · render_st_focus():6790 · state_style():6868 · ai_token():6885 · run_ai_scan():6892 · run_strat_scan():6965 · run_ichi_scan():6997 · ai_chart():7033 · push_notes():7060 · strat_steps_html():7101 · conf_checks_html():7112 · render_ai_opps():7137 · _live_pc():7331 · _side_chip():7339 · _side_cell():7350 · render_ai_detail():7355
- L7448 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():7459 · toast_later():7464 · flush_toasts():7469 · orders_check():7474 · _demo_sig():7490 · _orders_live_impl():7499 · demo_state():7526 · demo_resolve():7536 · demo_order():7556 · demo_limit():7609 · _log_col():7621 · _demo_actions():7627 · alloc_html():7693 · bot_profit_fig():7710 · _bot_when():7734 · _bots_body():7741 · render_bots_section():7886 · render_demo():7898 · px_step():7908 · result_line():7922 · sltp_inputs():7933 · _next_tp():7993 · orders_editor():7999 · _acct_opt():8045 · _demo_acc_cb():8049 · render_demo_accounts():8056 · _demo_create_form():8084 · _demo_manage():8111 · rc_resolve():8184 · rc_options():8203 · _san():8212 · _is_frac():8216 · risk_size():8221 · render_risk_calc():8244 · breach_html():8361 · _guard_keys():8377 · _guard_cb():8382 · pl_b():8395 · render_risk_panel():8408 · render_pending():8497 · _render_demo_body():8573
- L8908 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():8914 · div_settings_ui():8925 · div_guide_html():8980 · div_breakdown_html():8997 · _yf_period():9032
- L9038 Pair Lab: pl_cfg():9045 · pl_pairs():9052 · run_pair_lab():9065 · run_pair_detail():9092 · _pl_token():9104 · _pl_run_cb():9108 · _pl_to_bot_cb():9115 · _pl_kpi_row():9122 · render_pair_lab():9143 · render_pair_detail():9291
- L9369 Momentum rotation: ro_cfg():9374 · ro_universe():9383 · run_rotation():9390 · _ro_to_bot_cb():9407 · render_rotation():9412 · _worker_chip():9556 · _bot_uni_txt():9568 · _bot_size_txt():9575 · _bot_extra_html():9583 · _bot_auto_name():9641 · _bot_size_box():9652 · _flt_card():9660 · render_bot_form():9675 · _bot_form_special():9775 · _bot_add():9845 · render_short():9856 · render_own_filter():9878 · render_journal():10076
- L10131 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():10136 · _bt_quick_pick():10145 · _data_token():10151 · bt_cfg():10159 · _bt_xmin():10177 · _bt_reset():10183 · _bt_load():10193 · run_backtest():10226 · _bt_custom_rules():10247 · _bt_strategy_rules():10321 · _bt_strat_cb():10433 · _ichi_preset_cb():10440 · _bt_settings():10455 · _kpi():10514 · _bt_results():10519 · render_backtest():10763
- L10801 BÖLÜM: FOREX & HABERLER: _cal_sync():10806 · _cal_set():10810 · cal_currency_picker():10816 · render_calendar():10842 · render_forex():10917
- L11051 AKIŞ
- L11054 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():11070 · _entry_bg():11129 · _pw_norm():11152 · _pw_hash():11156 · _pw_check_raw():11162 · _pw_check():11173 · _same():11187 · _norm_email():11191 · _rec():11195 · _users_of():11201 · auth_store():11213 · auth_load():11244 · auth_user():11253 · _auth_write():11259 · auth_upsert():11279 · auth_remove():11301 · auth_save():11308 · owner_key():11313 · _temp_password():11321 · secrets_snippet():11325 · _auth_guard():11337 · _auth_locked():11342 · _auth_fail():11353 · _client_tag():11357 · auth_valid():11367 · is_owner():11388 · _sign_in():11392 · _auth_header():11450 · _auth_msg():11457 · _set_mode():11463 · _btn_link():11470 · _mask_email():11474 · _send_code():11479 · _where_hint():11500 · render_auth():11511 · _render_reset():11646 · _mail_temp_pw():11776 · users_admin():11790 · setup_status():11842 · imprint_html():11894 · render_footer():11932
- L11970 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():11975 · _vault_when():11979 · _vault_sum_txt():11987 · _vault_check():11993 · browser_vault():12028 · render_vault_prompt():12069 · storage_line_html():12104 · main():12171 · _mon():12209 · vtype_choice():12216 · checks_html():12235 · cycle_fig():12247 · yield_fig():12277 · debt_fig():12324 · timing_html():12342 · fair_value_html():12381 · _divst_live():12426 · _div_card():12454 · render_value_model():12469 · render_model_drivers():12572 · render_value_future():12652 · parse_peers():12921 · render_peer_editor():12930 · _quote_card():12969 · render_value_peers():12981 · render_value_cycle():13104 · render_value_quality():13204

## backend.py — 3.314 Zeilen · BACKEND_VERSION 5.44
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

## engine.py — 10.084 Zeilen · ENGINE_VERSION 5.44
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
- L3931 2) defansif: dividend_stats():3932 · ddm_two_stage():3993 · _trend():4006 · _row_check():4015 · defensive_models():4019 · _bn():4112
- L4122 3) büyüme teknolojisi: target_margin_dcf():4123 · reverse_target_dcf():4145 · ev_sales_regression():4166 · growth_models():4192 · recurring_checks():4251
- L4270 4) sermaye yoğun & donanım: roic_series():4271 · eva_value():4279 · hist_ev_ebitda():4299 · capital_models():4308 · cyclical_checks():4411
- L4439 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4441 · vol_ratio():4486 · price_gaps():4497 · tf_kind():4538 · _ib_row():4547 · _slope_word():4551 · _ma_row():4559 · _rsi_row():4577 · _macd_row():4594 · _stoch_row():4612 · _boll_row():4628 · _dir_row():4653 · _adx_row():4668 · _vol_row():4681 · _atr_row():4697 · _wt_row():4709 · _nw_row():4725 · _zones_row():4741 · _div_row():4768 · _vwap_row():4783 · indicator_board():4810
- L4910 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():4915 · _spread():4920 · quarter_path():4942
- L5078 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5084 · fiscal_quarters():5093 · _med_d():5250 · hist_rev_drop():5255 · hist_cagr():5266 · driver_hist():5274 · driver_trough():5366 · driver_margin_defaults():5374 · driver_defaults():5386 · driver_path():5412 · driver_sensitivity():5607 · setup_geometry():5633 · order_blocks():5709 · volume_spikes():5798 · bot_cfg():5873 · bot_signal_ai():5894 · bot_signal_filter():5938 · bot_slot():5960 · pair_slot():5968 · bot_size():5975 · bot_manage():5996 · ichi_bot_params():6149 · ichi_market_params():6154 · ichi_market_name():6163 · strat_params():6175 · strat_info():6212
- L6371 Doppelter Donchian: donchian_series():6372 · donchian_sim():6398 · _vx_at():6421 · strat_donchian():6433
- L6487 Flagge nach starkem Anstieg: _flag_at():6488 · strat_flag():6526
- L6579 Ichimoku (v5.1): ichimoku_series():6580 · ichi_kumo_ages():6597 · ichi_fresh_trigger():6613 · ichi_grade():6628 · ichi_age_text():6640 · _ichi_ok():6652 · _ichi_trend_ok():6662 · _ichi_bounce():6674 · _ichi_weekly_masks():6687 · _ichi_rule_masks():6710 · _ichi_rule_note():6726 · _ichi_classic():6740 · _ichi_staged_flags():6806 · _ichi_staged():6819 · strat_ichimoku():6901 · ichi_status():6929 · kijun_stop():6964 · cloud_stop():6980
- L7004 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():7005 · wavetrend_series():7025 · _wt_cross_up():7036 · _wt_touch():7041 · _wt_sig_at():7045 · strat_wavetrend():7060
- L7104 plan, teyitler, skor: strat_plan():7105 · _weekly():7211 · _ck():7229 · check_15m():7238 · checks_score():7249 · strat_checks():7260 · _strat_score():7534 · strat_evaluate():7538 · strat_apply_15m():7568 · strat_summary():7580 · strat_fresh():7606 · bot_signal_strat():7618 · channel_stop():7690
- L7704 grafikte çizim: _steps():7705 · strategy_geometry():7715
- L7951 backtest: describe_strategy():7957 · _bt_ichi_staged():8004 · backtest_strategy():8129 · cmf():8374 · momentum():8383 · vw_macd():8388 · div_inds():8450 · div_ind_text():8456 · div_series():8467 · div_context():8501 · _div_at():8520 · div_scan():8589 · div_signal_at():8603 · div_pack():8623 · div_targets():8645 · _div_hit_rows():8659 · strat_divergence():8672 · div_many():8759 · div_ind_stats():8788 · pair_key():8908 · pair_parse():8912 · pair_cfg():8926 · eg_pvalue():8944 · _ols():8957 · adf_t():8967 · half_life():8987 · eg_test():9002 · _pair_idx():9016 · pair_frame():9025 · pair_zscore():9037 · pair_backtest():9067 · pair_verdict():9167 · pair_analyze():9198 · pair_rank_key():9232 · pair_signal_live():9241 · rot_cfg():9303 · rot_universe():9319 · rot_frame():9332 · rot_scores():9351 · rot_pick():9387 · _month_last():9404 · _rot_risk_on():9412 · rot_backtest():9422 · rot_rank():9513 · _first_ok():9560 · _clamp():9568 · _bitem():9572 · core_inputs():9577 · _mult():9650 · core_models():9665 · _in_band():9713 · merge_methods():9717 · value_label():9739
- L9751 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():9794 · yoy_weekly():9805 · _nearest():9828 · si_frame():9839 · si_kpis():9896 · _ts_naive():9932 · _split_factor():9937 · si_split_adjust():9946 · _anchor_curve():9989 · si_fill():10001

## mock_data.py — 6.425 Zeilen · DATA_VERSION 5.44
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():78 · _pmap():103 · _num():112 · _g():120
- L129 Sembol evreni: _build_names():294 · company_name():318 · company_sector():322 · logo_url():326 · logo_state():341 · _logo_probe():349 · logo_check():368 · _logo_pool():384 · _seed():392
- L397 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():409 · _synth():421
- L444 Düşük seviye çekiciler: _clean_ohlc():446 · _split_batch():466 · _download():493 · _batch_short():507 · _batch_long():512 · _split_map():516 · _div_map():526 · get_history_max():539 · get_history():556 · get_ohlc():575 · _synth_intraday():587 · get_intraday():618 · add_emas():637
- L646 Fiyat özetleri (toplu): _ts_in():658 · us_hours():668 · _prev_session():686 · _et_min_de():696 · ext_window():703 · live_window():721 · live_merge():737 · us_regular_open():764 · ext_eligible():771 · market_phase():780 · _ext_phase_of():799 · _batch_ext():819 · _batch_ext5():826 · _ext_pick():832 · get_ext_quotes():904 · _ext_raw():938 · get_ext():956 · live_detail():977 · get_quotes():986 · _batch_live():1019 · get_live_quotes():1023 · get_quote():1049 · _mock_index_item():1060 · get_index_summary():1069
- L1088 Şirket / sembol detayı: _fi_get():1090 · _ts():1106 · _type_desc():1119 · _real_detail():1126 · _mock_detail():1200 · get_company_detail():1233
- L1246 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1255 · _age():1260 · _thumb_url():1271 · _parse_news_item():1282 · get_company_news():1317 · get_watchlist_news():1333 · _search_news():1347 · _top_score():1382 · _top_pick():1390 · get_forex_news():1410
- L1457 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1479 · _calendar_all():1484 · _cal_tokens():1561 · cal_num():1568 · cal_eval():1581 · _tv_fmt():1595 · _tv_calendar():1610 · _attach_actuals():1645 · get_calendar_rows():1684
- L1733 Makro şerit, pariteler: _series_or_synth():1735 · get_macro_strip():1743 · fx_all():1765 · fx_pairs():1769 · fx_pair_for_symbol():1773 · fx_symbol():1778 · fx_meta():1782 · get_fx_list():1789 · get_fx_history():1801
- L1809 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1811 · get_sector_performance():1815 · get_sector_month_perf():1822 · get_sector_constituents():1837
- L1852 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():1855 · get_earnings_map():1874 · earnings_days():1894
- L1906 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():1908 · _fallback_movers():1921 · get_top_movers():1928 · get_top_losers():1940 · _mv_queries():1967 · _mv_screen():1990 · _mv_trending():2010 · mv_region():2026 · _mv_row():2036 · _mv_fill_ext():2065 · _mv_mock_pool():2116 · get_mover_pool():2134 · mv_default_session():2164 · mv_live():2171 · rank_movers():2190 · get_movers():2221
- L2233 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2240
- L2247 Yaklaşan IPO'lar: _mock_ipos():2249 · get_upcoming_ipos():2263
- L2340 Fear & Greed (CNN): _fg_label():2342 · get_fear_greed():2361
- L2383 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2386
- L2427 Sembol arama (yerel + Yahoo Search): _local_type():2433 · search_symbols():2448
- L2478 Teşhis: get_data_health():2481 · _num_money():2510 · _nasdaq_screener():2526 · _snapshot_fallback():2541 · get_market_snapshot():2561 · get_daily_batch():2593 · get_intraday_batch():2614 · _rss_fetch():2643 · _rss_to_items():2675 · _yahoo_rss():2704 · _google_rss():2713 · _dedupe_news():2721
- L2732 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2734 · get_statements():2750 · _fiscal_year0():2769 · _pct_val():2782 · get_analyst():2790 · get_dividends():2955 · _div_disk():3005 · _yh_chart_month():3036 · get_yield_px():3064 · get_risk_free():3093 · peer_group():3107 · is_cyclical_industry():3115 · peer_universe():3120 · peer_source():3146 · get_peers():3160 · usd_rate():3193 · _okv():3230 · _info_safe():3238 · _px_for():3259 · _snap_cap():3276 · _val_from_info():3288 · _val_fill():3333 · get_valuation():3418 · _val_alt():3455 · get_valuations():3499 · sec_ua():3549 · sec_status():3553 · _sec_down():3558 · _sec_get():3564 · sec_pack():3588 · sec_unpack():3595 · _sec_mirror():3603 · sec_mirror():3615 · _sec_cik_map():3624 · sec_cik():3639 · _sec_filings():3649 · _local():3666 · sec_parse_instance():3670 · sec_parse_labels():3710 · _humanize():3744 · _sec_label():3756 · _days():3767 · sec_revenue_breakdown():3774 · sec_kpis():3845 · _sec_folder():3909 · _sec_filing_data():3914 · get_revenue_breakdown():3941 · _rev_breakdown_direct():3960
- L4012 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():4015
- L4115 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():4118 · _sec_instant_series():4256 · _sec_periods():4304 · get_sec_quarterly():4318 · _sec_facts_pack():4349 · get_av_quarterly():4417 · get_yf_quarterly_fin():4460 · _f_or_none():4514 · us_today():4519 · _nasdaq_earn_day():4523 · _finnhub_earn():4564 · earnings_week_start():4586 · get_earnings_week():4596 · _earn_scan():4615 · _yf_earn_dates():4627 · earnings_verdict():4649 · _earnings_info():4659 · get_earnings_info():4796 · uw_token():4836 · uw_status():4840 · _uw_get():4844 · get_uw_darkpool():4869 · text_sentiment():4963 · _mentions():4986 · _reddit_token():5003 · _reddit_posts():5020 · get_reddit_trending():5058 · _stocktwits():5082 · x_token():5111 · _gate_ok():5120 · _gate_fail():5125 · _gate_ok_reset():5132 · _gate_msg():5136 · _x_posts():5144 · finnhub_key():5179 · _finnhub_social():5183 · _score_posts():5235 · sentiment_label():5257 · hype_level():5263 · _social_sentiment():5278 · get_sentiment():5378 · sentiment_reset():5396 · news_text_score():5472 · news_type():5486 · _nitem():5498 · alphavantage_key():5510 · brave_key():5514 · _rss_news():5518 · _gated():5534 · _news_google():5552 · _news_yahoo():5558 · _news_sa():5563 · _news_nasdaq():5568 · _news_finnhub():5572 · _news_av():5593 · _brave_get():5627 · _brave_ts():5632 · _news_brave():5648 · _x_web():5664 · _sec_8k():5688 · get_wsb_top():5734 · get_stocktwits_trending():5753 · _news_scan():5772 · _news_pulse():5815 · get_news_pulse():5859 · _rate_score():5878 · hype_index():5883 · overall_sentiment():5956 · get_market_pulse():5971 · market_pulse_reset():5990 · _sec_ttm():6008 · _sec_annual():6048 · get_latest_basis():6062
- L6129 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():6174 · _finra_sym():6191 · finra_rows():6195 · _finra_si():6213 · get_share_profile():6243 · si_settlements():6292 · _mock_si():6307 · get_short_interest():6324 · si_schedule():6357
- L6370 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6375 · _mock_vix_bars():6394 · get_vix():6413

## chart.py — 3.548 Zeilen · CHART_VERSION 5.44 · UI_VERSION 5.44
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():850 · _list_version():858 · list_versions():863 · _list_component():875 · list_available():903 · sortable_list():907 · _macro_html():1067 · _macro_version():1074 · macro_versions():1079 · _macro_component():1092
- L1124 v5.12 — Browser-Sicherung (localStorage): _vault_component():1166 · vault():1180
- L1195 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1786 · world_clock():1800
- L1818 v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr): _radar_component():1980 · session_radar():1994
- L2006 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():2720 · semis_html():2725 · si_html():2730 · _ms_lt():2736 · _lt_ser():2744 · vix_data():2749 · vix_html():2796 · econ_html():3394 · _nokbd_sel():3467 · macro_available():3474 · macro_map():3478 · render_chart():3488 · check_alerts():3512 · alert_text():3546

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.44
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.116 Zeilen · ECON_VERSION 5.44
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():91 · _rec():102 · _now():243 · _num():247 · _rnd():257 · _headers():261 · _get():266 · _post():277 · _note():294 · _get_retry():298 · set_keys():309 · _mdate():321 · _period_to_date():325 · _sdmx_rows():337 · _series():349 · _is_quarterly():355 · parse_oecd():367 · fetch_oecd():402 · parse_oecd_q():443 · parse_bls():482 · parse_dbnomics():507 · fetch_bls():527 · parse_bea():555 · fetch_bea():582 · parse_gh():604 · fetch_gh():626 · _wb_rows():646 · parse_wb_latest():654 · parse_wb_gold():669 · fetch_wb():692 · fetch_ecb():710 · _gidx():732 · _qidx():736 · transform():740 · encode():764 · _raw_of():776 · resolve():797 · _cinfo():825 · _g20():830 · xbars():834 · _qlab():874 · heat():878 · meta():903 · build_payload():908 · _snap_path():953 · load_snapshot():957 · save_snapshot():966 · _usable():978 · refresh():982 · _set_snap():1024 · _bg_refresh():1030 · start_refresh():1043 · _due():1053 · get_econ():1066 · is_loading():1108 · reset_cache():1113

## worker.py — 150 Zeilen · WORKER_VERSION 5.44
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 184 Zeilen · BROKER_VERSION 5.44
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

