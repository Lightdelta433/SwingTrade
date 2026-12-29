# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 17.117 Zeilen · APP_VERSION 5.76
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Stock Brief → render_brief · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():86 · _reload_lock():93 · _stale_opt():98
- L140 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():142 · _boot_config():155 · _monitor_boot():198
- L206 Tasarım sabitleri
- L255 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():260 · _light_fig():272 · _time_x():286 · _smooth_pan():304 · _no_overlap():324 · plot():360 · picked_x():375 · table():390 · button():394 · toggle():398 · lmap():425 · H():430 · _ai_cap_add():448
- L461 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():467 · _qp():522 · _pl_v514():546 · _profile_of_session():564 · _profile_load():595 · _save_state():635 · link():730 · _consume():736 · anchor():757 · reorder_merge():765 · apply_move():777 · move_item():798
- L860 Biçim yardımcıları: safe_url():862 · esc():867 · tr():872 · pct():882 · chg():892 · ext_html():903 · ext_text():909 · ext_row():914 · px_when():919 · pdec():933 · money():943 · big():951 · col():964 · _av_ini():971 · avatar():976 · svg_spark():1000 · src_chip():1015 · badge():1023 · seg():1027 · step_head():1052
- L1058 Stil
- L2213 Grafikler: _layout():2215 · _rangebreaks():2225 · _draws_v571():2258 · handle_chart_event():2274 · apply_pending_tf():2302 · render_big_chart():2311 · candle_label():2341 · price_chart():2349 · compute_tech():2382 · gauge():2408 · pivots():2423
- L2432 Üst bar + arama: render_search():2462 · theme_vars():2590 · theme_css():2604 · panel():2622 · notes_body():2628 · _notify_save():2660 · notify_settings():2675 · notify_pull():2765 · _pulse_live_impl():2802 · _tail_open():2824 · _chart_tail_body():2839 · account_body():2862 · render_sidebar():2913 · _ibkr_card():2963 · render_header():3005 · health_panel():3031
- L3048 BÖLÜM: PİYASALAR: range_controls():3050 · period_stats():3065
- L3080 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():3086 · _est_snapshot():3093 · earnings_card():3101 · _ecal_item():3204 · _ecal_slot():3235 · render_earnings_week():3247 · _next_earn_txt():3314 · render_chart_panel():3328 · _beta_calc():3409 · _key_stats_html():3427 · grade_color():3519 · _grade_cached():3533 · _toggle_ind():3537 · render_tech():3542 · render_sr():3651 · news_link():3684 · news_rows():3693
- L3716 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3718 · list_event():3734 · _wl_set():3745 · watch_list_ui():3754 · _wl_resolve():3791 · _wl_pick():3814 · _wl_label():3830 · render_watchlist_compact():3835 · squarify():3885 · html_treemap():3928 · heat_color():3950 · render_sector_block():3955 · render_sector_map():3973 · _mv_cap_txt():4007 · _ipo_clean():4017 · _ipo_watch():4044 · render_movers():4061 · _toggle_wc():4146 · _world_clock_body():4151 · render_world_clock_block():4171 · _macro_fallback():4192 · _macro_section():4210 · _econ_section():4252 · _econ_mp():4275 · _econ_render():4282 · _econ_poll_impl():4299 · render_piyasalar():4323
- L4403 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():4405 · value_bundle():4462 · _pe_hist():4584 · _eps_last_chain():4605 · vp_state():4655 · vp_kwargs():4736 · build_path():4766 · _vg_changed():4779 · _vg_reset():4795 · render_basis():4805 · value_cfg():4841 · _model_kwargs():4950 · fin_bar_chart():4954 · rgba():4972 · _clean():4980 · bar_fig():4984 · line_fig():5015 · eps_proj_fig():5035 · _scatter_pts():5065 · _label_slots():5078 · peer_scatter():5130 · fair_path_chart():5195 · quarter_bar_fig():5285 · _src_badge():5322 · render_quarters():5334 · _cell():5442 · _nm():5464 · _vmark():5469 · render_value():5480 · _vgrid_k():5548 · _vname_html():5554 · _brand_color():5566 · _full_name():5582 · render_value_head():5594 · _qv():5690
- L5702 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():5713 · quarters_fig():5719 · _fy_tag():5773 · render_fund_quarters():5778 · _quarter_table():5837 · render_analyst_panel():5895 · _an_rating():5921 · _an_gauge():5929 · _an_chip():5953 · _an_cards():5960
- L6070 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():6101 · _fd_close():6105 · _fd_year_cb():6115 · _fd_cat_cb():6125 · _fd_chg():6131 · fd_fig():6143 · render_fund_drill():6190 · render_value_fundamentals():6340 · _sc_chg():6415 · _fund_rest():6421 · fmt_count():6487 · _fy_label():6500 · render_revenue_mix():6507
- L6603 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():6608 · _ms():6621 · _rnd():6629 · render_lt_semis():6637 · _si_options():6666 · _si_label():6676 · _si_fmt_sh():6681 · si_data():6689 · render_lt_short():6717 · render_lt_vix():6780 · _quote_box():6794 · render_lt_quote():6802 · render_longterm():6812
- L6881 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():6884 · get_regime():6897 · _flt_reset():6908 · cond_editor():6917 · render_filter_editor():6942
- L6973 kayıtlı filtreler: flt_snapshot():6974 · apply_pending_filter():6981 · render_saved_filters():7001 · _seed_journal():7062 · opp_chart():7075
- L7095 YAPAY ZEKA TRADE FIRSATLARI: _pl():7115 · _plf():7119 · st_overlay():7124 · _bar_date():7206 · render_flow_box():7213 · _sbar():7290 · render_market_pulse():7296 · render_sentiment_box():7369 · _pulse_section():7479 · strat_legend():7489 · render_st_focus():7511 · state_style():7589
- L7607 v5.58 — Backtest-Regeln 2026/27 (Auswertung von 11 Studien) · nur Scanner, Plan und Journal; Bots unverändert: bt26_context():7714 · bt26_session():7726 · bt26_counts():7736 · bt26_count_line():7745 · bt26_tag():7757 · bt26_detail_html():7767 · render_bt_lessons():7786
- L7844 YAPAY ZEKA TRADE FIRSATLARI (devamı): tarama + liste: ai_token():7845 · run_ai_scan():7852 · run_strat_scan():7930 · run_ichi_scan():7967 · ai_chart():8003 · push_notes():8030 · strat_steps_html():8073 · conf_checks_html():8084 · render_ai_opps():8109 · _live_pc():8306 · _side_chip():8314 · _side_cell():8325 · render_ai_detail():8330
- L8434 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():8445 · toast_later():8450 · flush_toasts():8455 · orders_check():8460 · _demo_sig():8476 · _orders_live_impl():8485 · demo_state():8512 · demo_resolve():8522 · demo_order():8542 · demo_limit():8595 · _log_col():8607 · _demo_actions():8613 · alloc_html():8679 · bot_profit_fig():8696 · _bot_when():8720 · _bots_body():8727 · render_bots_section():8872 · render_demo():8884 · px_step():8894 · result_line():8908 · sltp_inputs():8919 · _next_tp():8979 · orders_editor():8985 · _acct_opt():9031 · _demo_acc_cb():9035 · render_demo_accounts():9042 · _demo_create_form():9070 · _demo_manage():9097 · rc_resolve():9170 · rc_options():9189 · _san():9198 · _is_frac():9202 · risk_size():9207 · render_risk_calc():9230 · breach_html():9347 · _guard_keys():9363 · _guard_cb():9368 · pl_b():9381 · render_risk_panel():9394 · render_pending():9483 · _render_demo_body():9559
- L9913 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():9919 · div_settings_ui():9930 · div_guide_html():9985 · div_breakdown_html():10002 · _yf_period():10037
- L10043 Pair Lab: pl_cfg():10050 · pl_pairs():10057 · run_pair_lab():10070 · run_pair_detail():10097 · _pl_token():10109 · _pl_run_cb():10113 · _pl_to_bot_cb():10120 · _pl_kpi_row():10127 · render_pair_lab():10148 · render_pair_detail():10296
- L10374 Momentum rotation: ro_cfg():10379 · ro_universe():10388 · run_rotation():10395 · _ro_to_bot_cb():10412 · render_rotation():10417 · _worker_chip():10561 · _bot_uni_txt():10573 · _bot_size_txt():10580 · _bot_extra_html():10588 · _bot_auto_name():10646 · _bot_size_box():10657 · _flt_card():10665 · render_bot_form():10680 · _bot_form_special():10780 · _bot_add():10850 · render_short():10861 · render_own_filter():10891 · render_journal():11089
- L11149 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():11154 · _bt_quick_pick():11163 · _data_token():11169 · bt_cfg():11177 · _bt_xmin():11195 · _bt_reset():11201 · _bt_load():11211 · run_backtest():11244 · _bt_custom_rules():11265 · _bt_strategy_rules():11339 · _bt_strat_cb():11451 · _ichi_preset_cb():11458 · _bt_settings():11473 · _kpi():11532 · _bt_results():11537 · render_backtest():11781
- L11819 BÖLÜM: FOREX & HABERLER: _cal_sync():11824 · _cal_set():11828 · cal_currency_picker():11834 · render_calendar():11860 · render_forex():11935
- L12071 AKIŞ
- L12074 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():12090 · _eb_wave():12264 · _entry_bg():12270 · _pw_norm():12312 · _pw_hash():12316 · _pw_check_raw():12322 · _pw_check():12333 · _same():12347 · _norm_email():12351 · _rec():12355 · _users_of():12361 · auth_store():12373 · auth_load():12404 · auth_user():12413 · _auth_write():12419 · auth_upsert():12439 · auth_remove():12461 · auth_save():12470 · owner_key():12475 · _temp_password():12483 · secrets_snippet():12487 · _auth_guard():12499 · _auth_locked():12504 · _auth_fail():12515 · _client_tag():12519 · auth_valid():12529 · is_owner():12550 · _sign_in():12554 · _auth_header():12612 · _auth_msg():12619 · _set_mode():12625 · _btn_link():12632 · _mask_email():12636 · _send_code():12641 · _where_hint():12662 · render_auth():12673 · _render_reset():12808 · _mail_temp_pw():12938 · users_admin():12952 · setup_status():13004 · imprint_html():13059 · render_footer():13106
- L13144 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():13149 · _vault_when():13153 · _vault_sum_txt():13161 · _vault_check():13167 · browser_vault():13202 · render_vault_prompt():13243 · storage_line_html():13278 · _fx_loader():13476
- L13495 v5.59 — Pulse AI asistanı: sol menüden açılan panel (ai_help.py: Gemini → Groq → OpenRouter → sözlük): ai_note():13558 · _ai_strat_name():13566 · _ai_bot_kb():13576 · _ai_knowledge():13591 · _ai_looking():13605 · _ai_words():13634 · _ai_screen():13647 · _ai_chips():13694 · _ai_open():13721 · _ai_toggle():13727 · _ai_close():13731 · _ai_chip_cb():13735 · ai_explain():13742 · render_ai_launcher():13842 · _ai_md():13854 · _ai_msgs_html():13873 · ai_panel():13886
- L13942 v5.67 — Stock Brief („Search a stock“): Suche, Kopfkarte, Tabs Overview · Fundamentals · Technicals · News & X: _sbi():14034 · _sb_icon_for():14039 · _sb_g():14044 · _sb_pick():14056 · _sb_wl():14070 · _sb_si_slim():14079 · sb_bundle():14088 · _sb_intraday():14175 · _sb_theme():14192 · _sb_news_lines():14198 · _sb_spark():14230 · _sb_hero():14245 · _sb_card():14323 · _sb_title():14327 · _sb_first_sentence():14333 · _sb_short():14339 · _sb_business_points():14357 · _sb_segments():14391 · _sb_overview():14405 · rb_cur():14684 · _sb_meter():14688 · _sb_adv():14694 · _sb_fund():14740 · _sb_chart():14853 · _sb_gauge():14966 · _sb_tech():14980 · _sb_news_fig():15116 · _sb_news():15170 · _sb_ago():15334 · _sb_ts():15350 · _sb_sent():15358 · _sb_xcard():15366 · _sb_split():15444 · _sb_grok_poll():15456 · render_brief():15464 · main():15723 · _mon():15782 · vtype_choice():15789 · checks_html():15808 · cycle_fig():15820 · _eq_prices():15851 · _demo_eq_series():15865 · yield_fig():15878 · debt_fig():15942 · timing_html():15960 · fair_value_html():15999 · _divst_live():16051 · _pays_dividend():16079 · _div_card():16105 · render_value_model():16120 · _fair_parts():16173 · _value_model_tail():16224 · render_model_drivers():16261 · render_value_future():16341 · _dcf_ok():16614 · _fcf_line():16619 · _dcf_card():16639 · _value_future_tail():16687 · parse_peers():16710 · render_peer_editor():16719 · _quote_card():16759 · _is_fin():16784 · render_value_peers():16793 · render_value_cycle():16943 · render_value_quality():17062

## backend.py — 3.401 Zeilen · BACKEND_VERSION 5.76
Speicher (lokal / GitHub [pulse_store]), Logins, Profile, Demo-Konten, Bots, Monitor, Mails
- L1 Anfang: _flock():58 · _FileLock [class]:83 · configure():122
- L132 1) Kalıcı depo: store_mode():138 · store_status():143 · _gh():149 · _local_path():160 · _local_read():164 · _local_mtime():172 · _local_write():181 · _kv_load():197 · kv_get():234 · kv_loaded():249 · _gh_put():258 · _push_one():284 · kv_put():308 · kv_flush():333 · kv_flush_async():343
- L355 2) E-posta (SMTP · Gmail uygulama şifresi): mail_ready():357 · send_mail():362 · otp_issue():399 · otp_cancel():415 · otp_check():420
- L439 3) Push (ntfy): new_topic():441 · push_server():445 · send_push():449
- L470 Kullanıcı profilleri (izleme listesi, alarmlar, bildirim ayarları …): notify_prefs():477 · profiles():487 · profile_get():491 · profile_put():495 · profile_remove():510
- L518 v5.13 — Short-Interest-Verlauf dauerhaft (Long Term): si_merge():528
- L575 Bildirim kutusu + gönderim: _state():581 · _state_save():589 · _inbox_box():595 · inbox_since():603 · deliver():608 · notify_once():647
- L658 4) İzleyici: _fmt():665 · _money():672 · alert_hit():687 · check_prices():708 · earnings_summary():739 · check_earnings():772 · check_macro():842 · _engine():890 · inst_ccy():895 · fx_mult():911 · demo_new():926 · demo_clean_name():935 · _demo_all():941 · _demo_user():946 · _bot_v514():981 · _bot_v515():1007 · demo_user():1019
- L1024 v5.12 — Browser-Sicherung (localStorage): server_blank():1034 · _acct_pristine():1043 · demo_blankish():1052 · backup_weight():1063 · profile_weight():1072 · user_gen():1079 · _server_copy():1085 · _backup_trim():1095 · backup_blob():1105 · _email_h():1121 · backup_summary():1125 · server_summary():1134 · backup_check():1140 · backup_restore():1172 · demo_accounts():1194 · _demo_save_user():1208 · demo_get():1218 · demo_put():1224 · demo_edit():1239 · _name_taken():1249 · demo_create():1254 · demo_switch():1275 · demo_rename():1287 · demo_delete():1302 · demo_reset():1320 · pos_orders():1342 · demo_set_orders():1349 · _apply_plan():1408 · demo_trade():1423 · demo_value():1500 · demo_equity_curve():1532 · demo_stats():1632 · demo_open_risk():1645 · guard_default():1664 · guard_cfg():1669 · guard_limit():1691 · guard_period_start():1699 · guard_status():1706 · guard_locked():1729 · guard_eval():1734 · guard_check():1762 · guard_set():1772 · pend_list():1825 · pend_syms():1829 · pend_add():1833 · pend_reserved():1889 · pend_free():1895 · pend_cancel():1900 · pend_hit():1912 · pend_check():1922 · sym_market():1993 · market_label():2006 · _fut_open():2010 · _day_hours():2024 · market_open():2036 · market_next_open():2049 · market_status():2075 · _eq_point():2090 · bot_new():2099 · rot_month():2140 · rot_due():2144 · bot_stats():2149 · us_session_open():2163 · _bars15():2168 · _real():2192
- L2196 v5.12 — Ichimoku-Stage + bestes Paar automatisch: ichi_auto_pick():2203 · _pairs_rank():2241 · pairs_auto_list():2270 · bots_collect():2295 · _bot_used():2543 · bots_apply():2556 · _leg_trade():2700 · _pairs_apply():2714 · _rot_apply():2841 · _exit_reason():2920 · trail_spec():2940 · has_orders():2951 · apply_exits():2958 · _live_hit():3011 · orders_tick():3047 · _run_hooks():3120 · bots_tick():3131 · _bots_tick_acct():3146 · check_buzz():3228 · monitor_tick():3268 · worker_beat():3305 · worker_info():3314 · run_worker():3321 · _loop():3353 · start_monitor():3381 · monitor_status():3395

## engine.py — 11.987 Zeilen · ENGINE_VERSION 5.76
Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten
- L29 Biçim yardımcısı (Türkçe sayı): fmt_num():31 · _last():48 · _ok():56
- L61 Temel indikatör serileri: sma():63 · ema():68 · rsi():73 · stoch_k():82 · williams_r():89 · cci():96 · mfi():104 · macd():114 · atr():120 · boll_pctb():128 · relvol():135 · pct_ret():140 · _bench_rs():144 · _const():152 · find_indicators():236 · fmt_ind_value():264
- L280 KOŞUL MOTORU: suggested_condition():312 · normalize_conds():317 · cond_text():342 · needed():347 · compute_series():356 · _rhs():369 · eval_series():375 · eval_last():398
- L424 SWING TARAYICI: classify_setup():431 · trade_levels():449 · _score():478 · scan():488
- L530 PİYASA REJİMİ: market_regime():532 · _extra_need():584 · describe():593 · _bt_finish():622 · backtest():671 · wavetrend():802 · nadaraya_watson():812 · pivot_points():832 · divergences():856 · ranked_sr_zones():892 · bollinger():950 · stoch():958 · adx():968 · supertrend():982 · vidya():1009 · volatility_stop():1050 · obv():1078
- L1085 Formasyon tespiti — klasik grafik formasyonları: _slope():1087 · chart_patterns():1096 · _f():1202 · _g_momentum():1206 · _g_form():1265 · _g_volume():1294 · _g_rr():1333 · _g_trend():1387 · _g_volat():1425 · grade():1464 · _grade_text():1506 · _fit():1550 · _state():1563 · _vol_x():1575 · _close_pos():1581 · setup_patterns():1587 · _touches():1741 · _touch_idx():1752 · _prior_trend():1763 · _st_done():1772 · _gp():1803 · _st_rect():1807 · _st_res():1862 · _seq():1918 · _st_tri():1934 · _env_line():1988 · _st_flag():1997 · _st_hs():2072 · st_patterns():2122 · st_geometry():2163
- L2176 v5.11 — mum formasyonları (bonus): candle_patterns():2186 · candles_for():2263 · candle_text():2268 · confirm_15m():2278 · swing_plan():2338 · ai_cfg():2424 · ai_regime():2435 · ai_prefilter():2457 · strat_universe():2486 · ai_evaluate():2504 · _day_chg():2563 · ai_fresh_breakout():2575 · ai_apply_15m():2586 · ai_summary():2600 · _row():2673 · _vals():2689 · _d():2703 · financials():2714 · extend_annual():2757 · cagr():2839 · yoy():2851 · sh_returns():2859 · fin_ratios():2901 · _share_chg():2931 · _money():2943 · _arrow():2954
- L2960 kalite skorları: piotroski():2961 · altman_z():3001 · consistency():3028
- L3061 değerleme: hist_eps_drop():3062 · value_path():3079 · value_sensitivity():3217 · dcf_start_fcf():3238 · dcf():3253 · reverse_dcf():3284 · pe_band():3307
- L3335 döngüsellik: _drawdowns():3336 · cyclicality():3361 · seasonality():3405 · _month_rets():3426 · seasonality_full():3438
- L3470 değer notu: _score_band():3476 · value_grade():3486
- L3579 grafik serileri: pe_series():3580 · pe_series_ttm():3601 · underwater():3652 · altman_contrib():3658 · _med():3724 · _pctl():3729 · _last_ok():3734 · _industry_type():3741 · class_metrics():3756 · _metric_scores():3784 · classify_company():3807
- L3876 iskonto oranı: capm():3877 · wacc_calc():3883 · _shares():3892 · _method():3899 · blend():3909 · _year_end_price():3969
- L3984 1) döngüsel & emtia: normalized_earnings():3985 · pb_roe():4020 · zigzag():4052 · _fy_end():4085 · cycle_timing():4097
- L4236 2) defansif: dividend_stats():4237 · ddm_two_stage():4298 · _trend():4311 · _row_check():4320 · defensive_models():4324 · _bn():4417
- L4427 3) büyüme teknolojisi: target_margin_dcf():4428 · reverse_target_dcf():4450 · ev_sales_regression():4471 · growth_models():4497 · recurring_checks():4556
- L4575 4) sermaye yoğun & donanım: roic_series():4576 · eva_value():4584 · hist_ev_ebitda():4604 · capital_models():4613 · cyclical_checks():4717
- L4745 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4747 · vol_ratio():4792 · price_gaps():4803 · tf_kind():4844 · _ib_row():4853 · _slope_word():4857 · _ma_row():4865 · _rsi_row():4883 · _macd_row():4900 · _stoch_row():4918 · _boll_row():4934 · _dir_row():4959 · _adx_row():4974 · _vol_row():4987 · _atr_row():5003 · _wt_row():5015 · _nw_row():5031 · _zones_row():5047 · _div_row():5074 · _vwap_row():5089 · indicator_board():5116
- L5216 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():5221 · _spread():5226 · merge_quarters():5248 · quarter_path():5281
- L5417 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5423 · sec_fy_ends():5432 · fiscal_quarters():5456 · _med_d():5628 · hist_rev_drop():5633 · hist_cagr():5644 · driver_hist():5652 · driver_trough():5744 · driver_margin_defaults():5752 · driver_defaults():5764 · driver_path():5790 · driver_sensitivity():5985 · setup_geometry():6011 · order_blocks():6087 · volume_spikes():6176 · bot_cfg():6251 · bot_signal_ai():6272 · bot_signal_filter():6316 · bot_slot():6338 · pair_slot():6346 · bot_size():6353 · bot_manage():6374 · ichi_bot_params():6527 · ichi_market_params():6532 · ichi_market_name():6541 · strat_params():6553 · strat_info():6590
- L6774 Doppelter Donchian: donchian_series():6775 · donchian_sim():6801 · _vx_at():6824 · strat_donchian():6836
- L6890 Flagge nach starkem Anstieg: _flag_at():6891 · strat_flag():6929
- L6982 Ichimoku (v5.1): ichimoku_series():6983 · ichi_kumo_ages():7000 · ichi_fresh_trigger():7016 · ichi_grade():7031 · ichi_age_text():7043 · _ichi_ok():7055 · _ichi_trend_ok():7065 · _ichi_bounce():7077 · _ichi_weekly_masks():7090 · _ichi_rule_masks():7113 · _ichi_rule_note():7129 · _ichi_classic():7143 · _ichi_staged_flags():7209 · _ichi_staged():7222 · strat_ichimoku():7304 · ichi_status():7332 · kijun_stop():7367 · cloud_stop():7383
- L7407 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():7408 · wavetrend_series():7428 · _wt_cross_up():7439 · _wt_touch():7444 · _wt_sig_at():7448 · strat_wavetrend():7463
- L7507 plan, teyitler, skor: strat_plan():7508 · _weekly():7614 · _ck():7632 · check_15m():7641 · checks_score():7652 · strat_checks():7663 · _strat_score():7937 · strat_evaluate():7941 · strat_apply_15m():7971 · strat_summary():7983 · strat_fresh():8009 · bot_signal_strat():8021 · channel_stop():8093
- L8107 grafikte çizim: _steps():8108 · strategy_geometry():8118
- L8354 backtest: describe_strategy():8360 · _bt_ichi_staged():8407 · backtest_strategy():8532 · cmf():8777 · momentum():8786 · vw_macd():8791 · div_inds():8853 · div_ind_text():8859 · div_series():8870 · div_context():8904 · _div_at():8923 · div_scan():8992 · div_signal_at():9006 · div_pack():9026 · div_targets():9048 · _div_hit_rows():9062 · strat_divergence():9075 · div_many():9162 · div_ind_stats():9191 · pair_key():9311 · pair_parse():9315 · pair_cfg():9329 · eg_pvalue():9347 · _ols():9360 · adf_t():9370 · half_life():9390 · eg_test():9405 · _pair_idx():9419 · pair_frame():9428 · pair_zscore():9440 · pair_backtest():9470 · pair_verdict():9570 · pair_analyze():9601 · pair_rank_key():9635 · pair_signal_live():9644 · rot_cfg():9706 · rot_universe():9722 · rot_frame():9735 · rot_scores():9754 · rot_pick():9790 · _month_last():9807 · _rot_risk_on():9815 · rot_backtest():9825 · rot_rank():9916 · _first_ok():9964 · _clamp():9972 · _bitem():9976 · core_inputs():9981 · _mult():10070 · core_models():10085 · _in_band():10165 · merge_methods():10169 · value_label():10191
- L10203 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():10246 · yoy_weekly():10257 · _nearest():10280 · si_frame():10291 · si_kpis():10348 · _ts_naive():10384 · _split_factor():10389 · si_split_adjust():10398 · _anchor_curve():10441 · si_fill():10453
- L10539 v5.58 — Backtest-Lehren 2026/27 für Short Term (Auswertung von 11 Studien, Dez. 2026): _closes():10571 · vol_regime():10579 · session_state():10624 · _et_index():10653 · c15_timing():10661 · bt26_plan():10701 · _bt_row():10731 · bt26_apply():10735
- L10894 v5.67 — Stock Brief: Faktor-Noten, sechs Eigenschaften, technisches Bild mit Zonen / Retest: grade_letter():10909 · _num_ok():10919 · _interp():10923 · _clip():10935 · _wmean():10939 · _pchg():10946 · _nz():10950 · brief_quarters():10954 · ttm_at():10971 · _naive():11009 · momentum_score():11018 · valuation_score():11052 · growth_score():11084 · profit_score():11102 · revisions_score():11122 · factor_grades():11153
- L11200 Eigenschaften (Traits): _tone_of():11201 · brief_traits():11205
- L11436 technisches Bild: _flip_zones():11437 · _brief_patterns():11480 · chart_read():11640
- L11838 Kurzfassung, Bull / Bear: brief_focus():11839 · brief_horizon():11886 · brief_bull_bear():11946

## mock_data.py — 7.194 Zeilen · DATA_VERSION 5.76
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():78 · _pmap():127 · _safe_call():139 · _sflight():146 · _num():167 · _g():175
- L184 Sembol evreni: _build_names():349 · company_name():373 · company_sector():377 · logo_url():381 · logo_state():396 · _logo_probe():404 · logo_check():423 · _logo_pool():439 · _seed():447
- L452 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():464 · _synth():476
- L499 Düşük seviye çekiciler: _clean_ohlc():501 · _split_batch():521 · _download():548 · _batch_short():562 · _batch_long():567 · _split_map():571 · _div_map():581 · get_history_max():594 · get_history():611 · get_ohlc():630 · _synth_intraday():642 · get_intraday():673 · get_live_tail():701 · add_emas():741
- L750 Fiyat özetleri (toplu): _ts_in():762 · us_hours():772 · _prev_session():790 · _et_min_de():800 · ext_window():807 · live_window():825 · live_merge():841 · us_regular_open():868 · ext_eligible():875 · market_phase():884 · _ext_phase_of():903 · _batch_ext():923 · _batch_ext5():930 · _ext_pick():936 · get_ext_quotes():1008 · _ext_raw():1042 · get_ext():1060 · live_detail():1081 · binance_symbol():1100 · _utc_day():1107 · binance_daily():1115 · finnhub_quote():1142 · alt_quote():1167 · price_check():1173 · get_quotes():1186 · _batch_live():1229 · get_live_quotes():1233 · get_quote():1259 · _mock_index_item():1270 · get_index_summary():1279
- L1298 Şirket / sembol detayı: _fi_get():1300 · _ts():1316 · _type_desc():1329 · _real_detail():1336 · _mock_detail():1410 · get_company_detail():1443
- L1456 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1465 · _age():1470 · _thumb_url():1481 · _parse_news_item():1492 · get_company_news():1527 · get_watchlist_news():1543 · _search_news():1557 · _top_score():1592 · _top_pick():1600 · get_forex_news():1620
- L1667 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1689 · _calendar_all():1694 · _cal_tokens():1771 · cal_num():1778 · cal_eval():1791 · _tv_fmt():1805 · _tv_calendar():1820 · _attach_actuals():1855 · get_calendar_rows():1894
- L1943 Makro şerit, pariteler: _series_or_synth():1945 · get_macro_strip():1953 · fx_all():1975 · fx_pairs():1979 · fx_pair_for_symbol():1983 · fx_symbol():1988 · fx_meta():1992 · get_fx_list():1999 · get_fx_history():2011
- L2019 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():2021 · get_sector_performance():2025 · get_sector_month_perf():2032 · get_sector_constituents():2047
- L2062 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():2065 · get_earnings_map():2084 · earnings_days():2104
- L2116 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():2118 · _fallback_movers():2131 · get_top_movers():2138 · get_top_losers():2150 · _mv_queries():2177 · _mv_screen():2200 · _mv_trending():2220 · mv_region():2236 · _mv_row():2246 · _mv_fill_ext():2275 · _mv_mock_pool():2326 · get_mover_pool():2344 · mv_default_session():2374 · mv_live():2381 · rank_movers():2400 · get_movers():2431
- L2443 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2450
- L2457 Yaklaşan IPO'lar: _mock_ipos():2459 · get_upcoming_ipos():2473
- L2550 Fear & Greed (CNN): _fg_label():2552 · get_fear_greed():2571
- L2593 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2596
- L2654 Sembol arama (yerel + Yahoo Search): _local_type():2660 · search_symbols():2675
- L2705 Teşhis: get_data_health():2708 · _num_money():2737 · _nasdaq_screener():2753 · _snapshot_fallback():2768 · get_market_snapshot():2788 · get_daily_batch():2820 · get_intraday_batch():2841 · _rss_fetch():2870 · _rss_to_items():2902 · _yahoo_rss():2931 · _google_rss():2940 · _dedupe_news():2948
- L2959 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2961 · get_statements():2977 · _fiscal_year0():2996 · _pct_val():3009 · get_analyst():3017 · get_dividends():3197 · _div_disk():3247 · _yh_chart_month():3278 · get_yield_px():3306 · get_risk_free():3335 · peer_group():3349 · is_cyclical_industry():3357 · peer_universe():3362 · peer_source():3388 · get_peers():3402 · usd_rate():3435 · _okv():3472 · _info_safe():3480 · info_shared():3502 · _info_of():3509 · _px_for():3515 · _snap_cap():3532 · _val_from_info():3544 · _val_fill():3589 · get_valuation():3674 · _val_alt():3713 · _val_empty():3765 · _val_disk():3770 · peer_refill():3793 · get_valuations():3822 · sec_ua():3872 · sec_status():3876 · _sec_down():3881 · _sec_get():3887 · sec_pack():3911 · sec_unpack():3918 · _sec_mirror():3926 · sec_mirror():3938 · _sec_cik_map():3947 · sec_cik():3962 · _sec_filings():3972 · _local():3989 · sec_parse_instance():3993 · sec_parse_labels():4033 · _humanize():4067 · _sec_label():4079 · _days():4090 · sec_revenue_breakdown():4097 · sec_kpis():4168 · _sec_folder():4232 · _sec_filing_data():4237 · get_revenue_breakdown():4264 · _rev_breakdown_direct():4283
- L4335 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():4338
- L4438 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():4441 · _sec_instant_series():4582 · _sec_periods():4633 · get_sec_quarterly():4647 · _sec_metric_series():4699 · _sec_facts_pack():4739 · get_av_quarterly():4804 · get_yf_quarterly_fin():4847 · _f_or_none():4901 · us_today():4906 · _nasdaq_earn_day():4910 · _finnhub_earn():4951 · earnings_week_start():4973 · get_earnings_week():4983 · _earn_scan():5002 · _yf_earn_dates():5014 · earnings_verdict():5036 · _earnings_info():5046 · get_earnings_info():5183 · uw_token():5223 · uw_status():5227 · _uw_get():5231 · get_uw_darkpool():5256 · text_sentiment():5350 · _mentions():5373 · is_focused():5404 · _reddit_token():5422 · _reddit_posts():5439 · get_reddit_trending():5477 · _stocktwits():5501 · x_token():5530 · _gate_ok():5539 · _gate_fail():5544 · _gate_ok_reset():5551 · _gate_msg():5555 · _x_posts():5563 · finnhub_key():5598 · _finnhub_social():5602 · _score_posts():5654 · sentiment_label():5676 · hype_level():5682 · _social_sentiment():5697 · get_sentiment():5802 · _sentiment_fetch():5815 · sentiment_reset():5829 · news_text_score():5905 · news_type():5919 · _nitem():5931 · alphavantage_key():5943 · brave_key():5947 · _rss_news():5951 · _gated():5967 · _news_google():5985 · company_news_more():5992 · _news_yahoo():6006 · _news_sa():6011 · _news_nasdaq():6016 · _news_finnhub():6020 · _news_av():6041 · _brave_get():6075 · _brave_ts():6080 · _news_brave():6096 · _x_web():6112 · _sec_8k():6136 · get_wsb_top():6182 · get_stocktwits_trending():6201 · _news_scan():6220 · _news_pulse():6264 · get_news_pulse():6308 · _news_pulse_fetch():6321 · _rate_score():6336 · hype_index():6341 · overall_sentiment():6414 · get_market_pulse():6429 · market_pulse_reset():6447 · _sec_ttm():6465 · _sec_annual():6505 · get_latest_basis():6519
- L6588 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():6633 · _finra_sym():6650 · finra_rows():6654 · _finra_si():6672 · get_share_profile():6702 · si_settlements():6751 · _mock_si():6766 · get_short_interest():6783 · si_schedule():6816
- L6829 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6834 · _mock_vix_bars():6853 · get_vix():6872
- L6887 v5.67 — Stock Brief: Insider (Form 4 über Yahoo), von Optionen eingepreiste Bewegung, X über Grok (xAI): get_insiders():6891 · implied_move():6947 · xai_key():6980 · _grok_prompt():6994 · _grok_text():7006 · _grok_fetch():7021 · _grok_job():7080 · grok_x():7093
- L7126 v5.69 — Schneller laden: alle Daten einer Aktie parallel vorladen, Watchlist im Hintergrund vorwärmen: _pf_jobs():7136 · _pf_run():7154 · prefetch_symbol():7161 · prefetch_bg():7170

## chart.py — 3.705 Zeilen · CHART_VERSION 5.76 · UI_VERSION 5.76
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():117 · merge_cfg():122 · _to_4h():177 · _resample():198 · _to_weekly():207 · _to_monthly():211 · norm_lb():241 · lb_days():245 · _intraday_period():255 · lookback_start():265 · visible_bars():281 · chart_data():295 · lookback_note():322 · _ser():342 · build_payload():355 · key_zones():450 · data_token():471 · frontend_version():486 · _component():498 · missing_frontend():507 · _ver_tuple():855 · _list_version():863 · list_versions():868 · _list_component():880 · list_available():908 · sortable_list():912 · _macro_html():1072 · _macro_version():1079 · macro_versions():1084 · _macro_component():1097
- L1129 v5.12 — Browser-Sicherung (localStorage): _vault_component():1171 · vault():1185
- L1200 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1827 · world_clock():1841
- L1859 v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr): _radar_component():1964 · session_radar():1978
- L1990 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():2704 · semis_html():2709 · si_html():2714 · _ms_lt():2720 · _lt_ser():2728 · vix_data():2733 · vix_html():2780 · econ_html():3378 · _nokbd_sel():3451 · macro_available():3458 · macro_map():3462 · render_chart():3472
- L3494 v5.75 — Stock Brief: „Price, zones & momentum“ mit ziehbaren Bereichen (Kurs / RSI / MACD / ganze Höhe): _sbc_component():3635 · brief_chart():3654 · check_alerts():3669 · alert_text():3703

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.76
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.135 Zeilen · ECON_VERSION 5.76
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():92 · _rec():103 · _now():244 · _num():248 · _rnd():258 · _headers():262 · _get():267 · _post():278 · _note():295 · _get_retry():299 · set_keys():310 · _mdate():322 · _period_to_date():326 · _sdmx_rows():338 · _series():350 · _is_quarterly():356 · parse_oecd():368 · fetch_oecd():403 · parse_oecd_q():444 · parse_bls():483 · parse_dbnomics():508 · fetch_bls():528 · parse_bea():568 · fetch_bea():595 · parse_gh():617 · fetch_gh():639 · _wb_rows():665 · parse_wb_latest():673 · parse_wb_gold():688 · fetch_wb():711 · fetch_ecb():729 · _gidx():751 · _qidx():755 · transform():759 · encode():783 · _raw_of():795 · resolve():816 · _cinfo():844 · _g20():849 · xbars():853 · _qlab():893 · heat():897 · meta():922 · build_payload():927 · _snap_path():972 · load_snapshot():976 · save_snapshot():985 · _usable():997 · refresh():1001 · _set_snap():1043 · _bg_refresh():1049 · start_refresh():1062 · _due():1072 · get_econ():1085 · is_loading():1127 · reset_cache():1132

## worker.py — 150 Zeilen · WORKER_VERSION 5.76
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 251 Zeilen · BROKER_VERSION 5.76
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · read_summary():183 · _write_status():202 · _status_loop():216 · install():240

## connect.py — 588 Zeilen · CONNECT_VERSION 5.76
Eigenes Demo-Konto verknüpfen: Plattformen, nur lesen, verschlüsselte Schlüssel, Seitenleisten-Kachel, Dialog
- L1 Anfang: ConnectError [class]:47 · _num():52 · _call():60 · _hmac():86 · _snap():91 · _pos():97 · read_alpaca():111 · read_t212():125 · _okx():143 · read_okx():157 · read_binance():174 · _bybit():192 · read_bybit():200 · _bitget():212 · read_bitget():220 · _uid():263 · _keys():267 · _xor():277 · _seal():283 · _open():290 · can_save():298 · _load():302 · _store():314 · forget():334 · creds():345 · _mark():355 · _refresh():359 · snap():373 · connect():387 · disconnect():412 · wish_add():422 · wishes():438 · _ago():461 · cards():466 · _row():491 · _form():516 · _other():549 · body():564 · launcher():580

## alpaca_bot.py — 751 Zeilen · BOT_VERSION 1.1
Alpaca-Paper-Bot: Dip + Breakout (GitHub Action, ohne Server)
- L1 Anfang: BotError [class]:70 · dip_params():74 · brk_params():78 · Alpaca [class]:83 · session():203 · universe():217 · yahoo_prices():233 · load_prices():267 · check_prices():292 · dip_signals():304 · brk_signals():320 · signals():344 · exit_due():348 · fnum():371 · cid():378 · parse():382 · flat():389 · ledger():395 · splits():429 · equity():454 · last_close():465 · cents():470 · px_s():476 · Desk [class]:480 · targets():525 · protect():537 · run():558 · buy_dip():618 · buy_brk():641 · load_cfg():659 · summary():664 · write_signals():679 · scan_only():692 · main():705

## kraken_bot.py — 275 Zeilen · BOT_VERSION 1.1
Kraken-Papierkonto: Ichimoku + Donchian (GitHub Action, nur öffentliche Daten)
- L1 Anfang: BotError [class]:57 · get():62 · candles():77 · funding():96 · Source [class]:105 · raw_trades():121 · account():140 · is_open():174 · report():178 · text():201 · load():225 · main():236

## okx_bot.py — 599 Zeilen · BOT_VERSION 1.1
OKX-Demo-Bot: Ichimoku und Donchian auf X-Perps (GitHub Action, nur Spielgeld)
- L1 Anfang: BotError [class]:77 · OkxError [class]:81 · sign():89 · Okx [class]:94 · num():140 · contracts():147 · prepare():163 · money():183 · settle():197 · positions():209 · stops():219 · fmt():236 · Desk [class]:244 · lab():328 · stop_now():361 · run():375 · enter():450 · probe():476 · keys():505 · wait_night():511 · today_data():520 · show():530 · main():539

## ai_help.py — 471 Zeilen · AI_VERSION 5.76
Pulse AI (v5.59): Anbieter Gemini → Groq → OpenRouter mit Ausweichen, Sperrzeiten, Prompt, Glossar
- L42 yardımcılar: _key():43 · configured():51 · _cool():56 · _cooling():61 · status():66 · _err_text():76 · _retry_after():86 · _handle_fail():96 · _model_bad():111 · _mark_bad():115
- L120 model seçimi: _ver():121 · _gemini_models():126 · _groq_models():159 · _or_models():164
- L194 çağrılar: _call_gemini():195 · _call_openai():212 · _clean():230 · _try():237
- L276 kullanım sınırı: used_today():277 · _count():282
- L291 istem: system_prompt():300
- L320 sözlük: glossary():400
- L411 ana giriş: _norm_hist():412 · ask():427

## backtest_app.py — 1.100 Zeilen
Backtest Lab — eigene Streamlit-App (Oberfläche); Rechnen in btlab/
- L1 Anfang: _btlab_hot_reload():30
- L134 Speicher, Daten, Zugang: _secret():135 · get_store():145 · _store_for():152 · _pending_local():159 · local_copy_box():170 · _price_box():191 · _boxed():200 · CachedYahoo [class]:231 · get_source():243 · _intraday():250 · CachedIntraday [class]:255 · _earn_dates():279 · _earn_src():285 · CachedEarnings [class]:289 · get_earnings():304 · get_intraday():313 · gate():320
- L334 Formatierung: fmt():335 · cls():347 · badge():357
- L363 Formular: _opt():364 · _decimals():371 · group_inputs():376 · _tmpl():409 · form():417 · _load_rec_cached():604 · load_rec():609 · ledger_df():615
- L623 Ergebnisse: metrics_table():624 · equity_chart():651 · dd_chart():663 · regime_tables():677 · trade_log():727 · hold_tab():748 · _chart_payload():802 · chart_tab():806 · model_note():834 · scan_card():880 · show_result():894 · run_now():992 · intro():1009 · history_view():1028 · run_picker():1046 · main():1073

## btlab/config.py — 1.350 Zeilen
Backtest Lab: Einstellungen, Optionen, Ein-Änderung-Regel (diff)
- L1 Anfang: _c():85 · _n():90 · _i():95 · _sec():99
- L106 strateji parametreleri (engine sınırlarıyla aynı): _uses():161
- L430 v2.0: Qullamaggie / Martin Luk (btlab/traders.py): _trd():468 · _base_fields():559 · _bo_form():728
- L745 v3.3: eigene Suche (btlab/own.py)
- L805 filtreler
- L873 çıkışlar: strat_label():1016 · spec_of():1020 · field():1024 · is_crypto():1034 · visible():1042 · _cast():1065 · _num():1081 · norm_group():1089 · strong_bo():1115 · _compat():1125 · fixed_now():1163 · default_cfg():1172 · normalize():1182 · clean_tickers():1207 · flatten():1216 · diff():1229 · primary():1240 · describe():1260 · nice_key():1268 · fmt_num():1274 · nice_val():1281 · cfg_hash():1308 · _active():1320 · summary():1333

## btlab/universe.py — 258 Zeilen
Backtest Lab: Universen (S&P 500 / Nasdaq-100 historisch, Russell 2000, Krypto, eigene Liste)
- L1 Anfang: yahoo_sym():45 · _get():49 · _flat_cols():56 · parse_constituents():62 · parse_changes():69 · reconstruct():88 · is_member():103 · parse_iwm():113 · _iwm():127 · offline_lists():141 · _cached():161 · resolve():170 · _done():253

## btlab/data.py — 298 Zeilen
Backtest Lab: Kursdaten (Yahoo / Pickle), Fingerabdruck
- L1 Anfang: clean():16 · PickleSource [class]:37 · YahooSource [class]:69
- L108 v1.6: gün içi mumlar (kripto): clean_intraday():117 · IntradaySource [class]:137 · PickleIntraday [class]:255 · fingerprint():277 · calendar():286 · realized_vol():295

## btlab/strategies.py — 866 Zeilen
Backtest Lab: Signale 1:1 aus engine.py (Gen.at), Pattern breakout (AIGen)
- L1 Anfang: timeframe():31 · variants():45 · strat_params():67 · make():119 · _Base [class]:139 · Gen [class]:191 · CloudDay [class]:624 · _disk_path():687 · disk_get():696 · disk_put():712 · AIGen [class]:727 · ichimoku_tv():818 · tv_tag():833 · asof_true():837 · plan():845

## btlab/paper.py — 364 Zeilen
Backtest Lab v1.8: Studien-Strategien (VIX ETN, ORB-Retest, VP-MACD, KAMA) — PaperGen
- L1 Anfang: vix_symbols():38 · vix_ctx():42 · params():51 · _ema():64 · PaperGen [class]:68

## btlab/public.py — 267 Zeilen
Backtest Lab v1.9: öffentlich getestete Strategien (RSI(2), Double 7, IBS, …) — PubGen
- L1 Anfang: params():26
- L33 Börsenkalender (NYSE-Regelfeiertage): _holidays():34 · month_pos():48 · PubGen [class]:63 · why():232

## btlab/traders.py — 1.278 Zeilen
Backtest Lab v2.0: Qullamaggie / Martin Luk — Scan am Vorabend, Setup, Auslöser — TraderGen
- L1 Anfang: params():45
- L53 Scan: Rang im Universum + Marktfilter: market_code():54 · market_50():67 · growth():80 · _thr_market():85 · scan_ctx():113 · pack():147 · unpack():159
- L169 kleinere Kerzen: load_intraday():170 · _four():178
- L191 Tageswerte einer Aktie: _prev():192 · Daily [class]:196
- L241 Generator: TraderGen [class]:242 · chart_form():1213 · growth_at():1231 · stg_sec():1236 · why():1241

## btlab/usmarket.py — 249 Zeilen
Backtest Lab v2.2: ganzer US-Markt — Aktienliste (Nasdaq Trader), Kurspaket (Branch btlab-us), PackSource
- L1 Anfang: parse_traded():35 · scrub():58 · liquid():73 · write_pack():78 · Frames [class]:111 · Pack [class]:154 · pack():191 · PackSource [class]:235

## btlab/earnings.py — 158 Zeilen
Backtest Lab v2.1: Bilanztermine (SEC 8-K 2.02, Ersatz Yahoo) — EarningsSource, attach
- L1 Anfang: encode():23 · decode():32 · from_filings():36 · EarningsSource [class]:47 · FileEarnings [class]:109 · default_source():123 · active():128 · last_mask():132 · attach():143 · days_to():151

## btlab/exits.py — 521 Zeilen
Backtest Lab: Ausstiegsmotor (Strategie-Standard + Stop / Ziel / Trailing / Zeit)
- L1 Anfang: _ok():29 · fill_px():33 · simulate():44 · _cloud_shown():361 · _cloud_stop_name():384 · _g():425 · _trail_name():432 · why_text():464

## btlab/filters.py — 220 Zeilen
Backtest Lab: Marktregime (nur Vergangenheitsdaten) und Einstiegsfilter
- L1 Anfang: hysteresis():18 · Market [class]:35 · allow():134 · vol_scale():194 · regime_size():203

## btlab/sim.py — 937 Zeilen
Backtest Lab: ein Lauf (Universum → Daten → Signale → Filter → Ausstieg → Kennzahlen → Regime)
- L1 Anfang: _gen_key():40 · _make_one():46 · _prewarm():55 · _gen():123 · warm_bars():147 · warm_days():161 · mday():167 · _sig_daily():172 · _noop():178 · run():182 · _member_mask():538 · _trader_candles():549 · _trader_warn():586 · _scan_rec():596 · _earn_warn():606 · _intra_warn():616 · _realized_vol():638 · _sizing_run():644 · _side_kpis():664 · _mark_taken():676 · _vol_at():682 · _rank_inputs():689 · _rank_cv():695 · _when():707 · _trade():711 · trades_frame():856 · _checks():863 · _warnings():892 · _seal():904 · verdict():916

## btlab/metrics.py — 472 Zeilen
Backtest Lab: Kennzahlen, Portfoliomodell, Deflated Sharpe
- L1 Anfang: norm_cdf():27 · norm_ppf():31 · _live():59 · _gross():66 · daily_book():79 · _unit_path():129 · _val_path():157 · _num():168 · rank_day():176 · risk_returns():203 · _ret_path():269 · vol_returns():298 · plan_returns():360 · side_returns():376 · returns():398 · kpis():403 · exposure():437 · deflated_sharpe():458

## btlab/regime.py — 232 Zeilen
Backtest Lab: Regime-Analyse, Ex-post-Bärenphasen, Vorschläge (je eine Änderung)
- L1 Anfang: expost_phases():20 · detection_lag():51 · _pf():65 · matrix():70 · gap_stats():94 · _row():111 · suggestions():118 · bull_bear_table():221

## btlab/checks.py — 182 Zeilen
Backtest Lab: Lookahead-Test (abgeschnittene Daten), Ausführung, Daten, Stichprobe
- L1 Anfang: _same():19 · lookahead_signals():32 · _brief():62 · lookahead_market():69 · _entry_bad():99 · execution():108 · data_quality():151 · sample_size():166 · market_builder():173

## btlab/chartdata.py — 675 Zeilen
Backtest Lab: Trade-Chart-Daten (Indikatoren, Filterstreifen, Trades, Stop-Verlauf) → assets/
- L1 Anfang: _fin():32 · _r():39 · _s():43 · _Win [class]:48 · _labels():78 · _stock_state():85 · _decimals():96 · _cloud_panes():101 · _indicators():145 · _shapes():342 · _bar_ts():394 · build():401 · chart_height():657 · html():662 · frame_height():672

## btlab/store.py — 396 Zeilen
Backtest Lab: Speicher (lokal / GitHub btlab/), ledger.csv, LAB_NOTES.md
- L1 Anfang: _jsonable():30 · ledger_row():47 · _csv():68 · _dev_only():72 · hold_bytes():79 · hold_load():89 · _Base [class]:97 · LocalStore [class]:189 · GitHubStore [class]:217 · pending_runs():288 · copy_runs():295 · _f():329 · _num():341 · hold_txt():349 · _effect():358 · notes():368

## btlab/cli.py — 146 Zeilen
Backtest Lab: Kommandozeile für Claude
- L1 Anfang: _store():24 · _set():38 · main():53

