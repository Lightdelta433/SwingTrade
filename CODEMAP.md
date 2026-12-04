# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 12.501 Zeilen · APP_VERSION 5.17
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L89 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():91 · _boot_config():104 · _monitor_boot():136
- L144 Tasarım sabitleri
- L192 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():197 · _light_fig():209 · plot():223 · picked_x():235 · table():250 · button():254 · toggle():258 · lmap():285 · H():290
- L299 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():305 · _qp():358 · _pl_v514():382 · _profile_of_session():400 · _profile_load():431 · _save_state():471 · link():566 · _consume():572 · anchor():593 · reorder_merge():600 · apply_move():612 · move_item():633
- L695 Biçim yardımcıları: safe_url():697 · esc():702 · tr():707 · pct():717 · chg():727 · _ext_when():738 · _ext_tip():746 · ext_html():760 · ext_text():776 · ext_row():785 · px_when():797 · pdec():810 · money():820 · big():828 · col():841 · avatar():848 · svg_spark():864 · src_chip():879 · badge():887 · seg():891 · step_head():916
- L922 Stil
- L1783 Grafikler: _layout():1785 · _rangebreaks():1795 · handle_chart_event():1825 · apply_pending_tf():1853 · render_big_chart():1862 · candle_label():1891 · price_chart():1899 · compute_tech():1932 · gauge():1958 · pivots():1973
- L1982 Üst bar + arama: render_search():2010 · theme_vars():2138 · theme_css():2152 · panel():2170 · notes_body():2176 · _notify_save():2208 · notify_settings():2223 · notify_pull():2313 · _pulse_live_impl():2350 · account_body():2363 · render_sidebar():2414 · render_header():2441 · health_panel():2467
- L2484 BÖLÜM: PİYASALAR: range_controls():2486 · period_stats():2501
- L2516 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():2522 · _est_snapshot():2529 · earnings_card():2537 · _ecal_item():2640 · _ecal_slot():2671 · render_earnings_week():2683 · _next_earn_txt():2750 · render_chart_panel():2764 · grade_color():2853 · _grade_cached():2867 · render_tech():2871 · render_sr():2959 · news_link():2992 · news_rows():3001
- L3024 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3026 · list_event():3038 · _wl_set():3049 · watch_list_ui():3058 · render_watchlist_compact():3095 · squarify():3125 · html_treemap():3168 · heat_color():3190 · render_sector_block():3195 · render_sector_map():3213 · _mv_cap_txt():3248 · render_movers():3254 · _macro_fallback():3350 · _macro_section():3368 · render_piyasalar():3416
- L3478 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():3480 · value_bundle():3530 · vp_state():3638 · vp_kwargs():3719 · build_path():3749 · _vg_changed():3762 · _vg_reset():3778 · render_basis():3788 · value_cfg():3820 · _model_kwargs():3927 · fin_bar_chart():3931 · rgba():3949 · _clean():3957 · bar_fig():3961 · line_fig():3992 · eps_proj_fig():4012 · peer_scatter():4042 · fair_path_chart():4083 · quarter_bar_fig():4165 · _src_badge():4191 · render_quarters():4203 · _cell():4308 · _vmark():4326 · render_value():4335 · render_value_head():4372 · _qv():4443
- L4455 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():4466 · quarters_fig():4472 · _fy_tag():4526 · render_fund_quarters():4531 · _quarter_table():4590 · render_analyst_panel():4648
- L4754 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():4785 · _fd_close():4789 · _fd_year_cb():4799 · _fd_cat_cb():4809 · _fd_chg():4815 · fd_fig():4827 · render_fund_drill():4874 · render_value_fundamentals():5024 · _fund_rest():5089 · fmt_count():5133 · _fy_label():5146 · render_revenue_mix():5153
- L5241 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA) · v5.16 VIX · v5.17 Zitate: _lt_colors():5246 · _ms():5259 · _rnd():5267 · render_lt_semis():5275 · _si_options():5304 · _si_label():5314 · _si_fmt_sh():5319 · si_data():5327 · render_lt_short():5355 · render_lt_vix():5418 · _quote_box():5432 · render_lt_quote():5440 · render_longterm():5450
- L5514 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():5517 · get_regime():5530 · _flt_reset():5541 · cond_editor():5550 · render_filter_editor():5575
- L5606 kayıtlı filtreler: flt_snapshot():5607 · apply_pending_filter():5614 · render_saved_filters():5634 · _seed_journal():5695 · opp_chart():5708
- L5728 YAPAY ZEKA TRADE FIRSATLARI: _pl():5748 · _plf():5752 · st_overlay():5757 · _bar_date():5839 · render_flow_box():5846 · _sbar():5923 · render_market_pulse():5929 · render_sentiment_box():6002 · _pulse_section():6112 · strat_legend():6122 · render_st_focus():6144 · state_style():6222 · ai_token():6239 · run_ai_scan():6246 · run_strat_scan():6319 · run_ichi_scan():6351 · ai_chart():6387 · push_notes():6414 · strat_steps_html():6455 · conf_checks_html():6466 · render_ai_opps():6491 · _ext_sub():6685 · _ext_cell():6690 · _side_chip():6695 · _side_cell():6706 · render_ai_detail():6711
- L6803 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():6814 · toast_later():6819 · flush_toasts():6824 · orders_check():6829 · _demo_sig():6845 · _orders_live_impl():6854 · demo_state():6881 · demo_resolve():6891 · demo_order():6911 · demo_limit():6964 · _log_col():6976 · _demo_actions():6982 · alloc_html():7048 · bot_profit_fig():7065 · _bot_when():7089 · _bots_body():7096 · render_bots_section():7242 · render_demo():7254 · px_step():7264 · result_line():7278 · sltp_inputs():7289 · _next_tp():7349 · orders_editor():7355 · _acct_opt():7401 · _demo_acc_cb():7405 · render_demo_accounts():7412 · _demo_create_form():7440 · _demo_manage():7467 · rc_resolve():7540 · rc_options():7559 · _san():7568 · _is_frac():7572 · risk_size():7577 · render_risk_calc():7600 · breach_html():7717 · _guard_keys():7733 · _guard_cb():7738 · pl_b():7751 · render_risk_panel():7764 · render_pending():7853 · _render_demo_body():7929
- L8263 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():8269 · div_settings_ui():8280 · div_guide_html():8335 · div_breakdown_html():8352 · _yf_period():8387
- L8393 Pair Lab: pl_cfg():8400 · pl_pairs():8407 · run_pair_lab():8420 · run_pair_detail():8447 · _pl_token():8459 · _pl_run_cb():8463 · _pl_to_bot_cb():8470 · _pl_kpi_row():8477 · render_pair_lab():8498 · render_pair_detail():8646
- L8724 Momentum rotation: ro_cfg():8729 · ro_universe():8738 · run_rotation():8745 · _ro_to_bot_cb():8762 · render_rotation():8767 · _worker_chip():8911 · _bot_uni_txt():8923 · _bot_size_txt():8930 · _bot_extra_html():8938 · _bot_auto_name():8996 · _bot_size_box():9007 · _flt_card():9015 · render_bot_form():9030 · _bot_form_special():9130 · _bot_add():9200 · render_short():9211 · render_own_filter():9233 · render_journal():9431
- L9486 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():9491 · _bt_quick_pick():9500 · _data_token():9506 · bt_cfg():9514 · _bt_xmin():9532 · _bt_reset():9538 · _bt_load():9548 · run_backtest():9581 · _bt_custom_rules():9602 · _bt_strategy_rules():9676 · _bt_strat_cb():9788 · _ichi_preset_cb():9795 · _bt_settings():9810 · _kpi():9869 · _bt_results():9874 · render_backtest():10118
- L10156 BÖLÜM: FOREX & HABERLER: _cal_sync():10161 · _cal_set():10165 · cal_currency_picker():10171 · render_calendar():10197 · render_forex():10272
- L10396 AKIŞ
- L10399 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():10415 · _entry_bg():10474 · _pw_norm():10497 · _pw_hash():10501 · _pw_check_raw():10507 · _pw_check():10518 · _same():10532 · _norm_email():10536 · _rec():10540 · _users_of():10546 · auth_store():10558 · auth_load():10589 · auth_user():10598 · _auth_write():10604 · auth_upsert():10624 · auth_remove():10646 · auth_save():10653 · owner_key():10658 · _temp_password():10666 · secrets_snippet():10670 · _auth_guard():10682 · _auth_locked():10687 · _auth_fail():10698 · _client_tag():10702 · auth_valid():10712 · is_owner():10733 · _sign_in():10737 · _auth_header():10795 · _auth_msg():10802 · _set_mode():10808 · _btn_link():10815 · _mask_email():10819 · _send_code():10824 · _where_hint():10845 · render_auth():10856 · _render_reset():10991 · _mail_temp_pw():11121 · users_admin():11135 · setup_status():11187 · imprint_html():11239 · render_footer():11277
- L11315 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():11320 · _vault_when():11324 · _vault_sum_txt():11332 · _vault_check():11338 · browser_vault():11373 · render_vault_prompt():11414 · storage_line_html():11449 · main():11516 · _mon():11554 · vtype_choice():11561 · checks_html():11580 · cycle_fig():11592 · yield_fig():11622 · debt_fig():11641 · timing_html():11659 · fair_value_html():11698 · render_value_model():11743 · render_model_drivers():11847 · render_value_future():11927 · parse_peers():12196 · render_peer_editor():12205 · render_value_peers():12244 · render_value_cycle():12354 · render_value_quality():12448

## backend.py — 3.310 Zeilen · BACKEND_VERSION 5.17
Speicher (lokal / GitHub [pulse_store]), Logins, Profile, Demo-Konten, Bots, Monitor, Mails
- L1 Anfang: _flock():55 · _FileLock [class]:80 · configure():119
- L129 1) Kalıcı depo: store_mode():135 · store_status():140 · _gh():146 · _local_path():157 · _local_read():161 · _local_mtime():169 · _local_write():178 · _kv_load():194 · kv_get():231 · kv_loaded():246 · _gh_put():255 · _push_one():281 · kv_put():305 · kv_flush():330 · kv_flush_async():340
- L352 2) E-posta (SMTP · Gmail uygulama şifresi): mail_ready():354 · send_mail():359 · otp_issue():396 · otp_cancel():412 · otp_check():417
- L436 3) Push (ntfy): new_topic():438 · push_server():442 · send_push():446
- L467 Kullanıcı profilleri (izleme listesi, alarmlar, bildirim ayarları …): notify_prefs():474 · profiles():484 · profile_get():488 · profile_put():492 · profile_remove():507
- L515 v5.13 — Short-Interest-Verlauf dauerhaft (Long Term): si_merge():525
- L572 Bildirim kutusu + gönderim: _state():578 · _state_save():586 · _inbox_box():592 · inbox_since():600 · deliver():605 · notify_once():644
- L655 4) İzleyici: _fmt():662 · _money():669 · alert_hit():684 · check_prices():705 · earnings_summary():736 · check_earnings():769 · check_macro():839 · _engine():887 · inst_ccy():892 · fx_mult():908 · demo_new():923 · demo_clean_name():932 · _demo_all():938 · _demo_user():943 · _bot_v514():978 · _bot_v515():1004 · demo_user():1016
- L1021 v5.12 — Browser-Sicherung (localStorage): server_blank():1031 · _acct_pristine():1040 · demo_blankish():1049 · backup_weight():1060 · profile_weight():1069 · user_gen():1076 · _server_copy():1082 · _backup_trim():1092 · backup_blob():1102 · _email_h():1118 · backup_summary():1122 · server_summary():1131 · backup_check():1137 · backup_restore():1169 · demo_accounts():1191 · _demo_save_user():1205 · demo_get():1215 · demo_put():1221 · demo_edit():1236 · _name_taken():1246 · demo_create():1251 · demo_switch():1272 · demo_rename():1284 · demo_delete():1299 · demo_reset():1317 · pos_orders():1339 · demo_set_orders():1346 · _apply_plan():1405 · demo_trade():1420 · demo_value():1497 · demo_stats():1542 · demo_open_risk():1555 · guard_default():1574 · guard_cfg():1579 · guard_limit():1601 · guard_period_start():1609 · guard_status():1616 · guard_locked():1639 · guard_eval():1644 · guard_check():1672 · guard_set():1682 · pend_list():1735 · pend_syms():1739 · pend_add():1743 · pend_reserved():1799 · pend_free():1805 · pend_cancel():1810 · pend_hit():1822 · pend_check():1832 · sym_market():1903 · market_label():1916 · _fut_open():1920 · _day_hours():1934 · market_open():1946 · market_next_open():1959 · market_status():1985 · _eq_point():2000 · bot_new():2009 · rot_month():2050 · rot_due():2054 · bot_stats():2059 · us_session_open():2073 · _bars15():2078 · _real():2102
- L2106 v5.12 — Ichimoku-Stage + bestes Paar automatisch: ichi_auto_pick():2113 · _pairs_rank():2151 · pairs_auto_list():2180 · bots_collect():2205 · _bot_used():2453 · bots_apply():2466 · _leg_trade():2610 · _pairs_apply():2624 · _rot_apply():2751 · _exit_reason():2830 · trail_spec():2850 · has_orders():2861 · apply_exits():2868 · _live_hit():2920 · orders_tick():2956 · _run_hooks():3029 · bots_tick():3040 · _bots_tick_acct():3055 · check_buzz():3137 · monitor_tick():3177 · worker_beat():3214 · worker_info():3223 · run_worker():3230 · _loop():3262 · start_monitor():3290 · monitor_status():3304

## engine.py — 10.037 Zeilen · ENGINE_VERSION 5.17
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

## mock_data.py — 5.807 Zeilen · DATA_VERSION 5.17
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():76 · _pmap():101 · _num():110 · _g():118
- L127 Sembol evreni: _build_names():292 · company_name():316 · company_sector():320 · logo_url():324 · _seed():332
- L337 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():349 · _synth():361
- L384 Düşük seviye çekiciler: _clean_ohlc():386 · _split_batch():406 · _download():433 · _batch_short():447 · _batch_long():452 · _split_map():456 · get_history_max():467 · get_history():483 · get_ohlc():502 · _synth_intraday():514 · get_intraday():545 · add_emas():564
- L573 Fiyat özetleri (toplu): _ts_in():585 · us_hours():595 · _prev_session():613 · _et_min_de():623 · ext_window():630 · us_regular_open():648 · ext_eligible():655 · market_phase():664 · _ext_phase_of():683 · _batch_ext():703 · _batch_ext5():710 · _ext_pick():716 · get_ext_quotes():788 · get_ext():822 · get_quotes():843 · _batch_live():876 · get_live_quotes():880 · get_quote():906 · _mock_index_item():917 · get_index_summary():926
- L945 Şirket / sembol detayı: _fi_get():947 · _ts():963 · _type_desc():976 · _real_detail():983 · _mock_detail():1057 · get_company_detail():1090
- L1103 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1112 · _age():1117 · _thumb_url():1128 · _parse_news_item():1139 · get_company_news():1174 · get_watchlist_news():1190 · _search_news():1204 · get_forex_news():1228
- L1267 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1289 · _calendar_all():1294 · _cal_tokens():1371 · cal_num():1378 · cal_eval():1391 · _tv_fmt():1405 · _tv_calendar():1420 · _attach_actuals():1455 · get_calendar_rows():1494
- L1543 Makro şerit, pariteler: _series_or_synth():1545 · get_macro_strip():1553 · fx_all():1575 · fx_pairs():1579 · fx_pair_for_symbol():1583 · fx_symbol():1588 · fx_meta():1592 · get_fx_list():1599 · get_fx_history():1611
- L1619 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1621 · get_sector_performance():1625 · get_sector_month_perf():1632 · get_sector_constituents():1647
- L1662 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():1665 · get_earnings_map():1684 · earnings_days():1704
- L1716 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():1718 · _fallback_movers():1731 · get_top_movers():1738 · get_top_losers():1750 · _mv_queries():1777 · _mv_screen():1800 · _mv_trending():1820 · mv_region():1836 · _mv_row():1846 · _mv_fill_ext():1875 · _mv_mock_pool():1926 · get_mover_pool():1944 · mv_default_session():1974 · rank_movers():1981 · get_movers():2005
- L2016 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2023
- L2030 Yaklaşan IPO'lar: _mock_ipos():2032 · get_upcoming_ipos():2046
- L2092 Fear & Greed (CNN): _fg_label():2094 · get_fear_greed():2108
- L2130 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2133
- L2174 Sembol arama (yerel + Yahoo Search): _local_type():2180 · search_symbols():2195
- L2225 Teşhis: get_data_health():2228 · _num_money():2257 · _nasdaq_screener():2273 · _snapshot_fallback():2288 · get_market_snapshot():2308 · get_daily_batch():2340 · get_intraday_batch():2361 · _rss_fetch():2390 · _rss_to_items():2422 · _yahoo_rss():2451 · _google_rss():2460 · _dedupe_news():2468
- L2479 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2481 · get_statements():2497 · _fiscal_year0():2516 · _pct_val():2529 · get_analyst():2537 · get_dividends():2702 · get_risk_free():2715 · peer_group():2729 · is_cyclical_industry():2737 · peer_universe():2742 · peer_source():2768 · get_peers():2782 · usd_rate():2815 · _okv():2852 · _info_safe():2860 · _px_for():2881 · _snap_cap():2898 · _val_from_info():2910 · _val_fill():2951 · get_valuation():3031 · get_valuations():3064 · _sec_get():3107 · _sec_cik_map():3114 · sec_cik():3124 · _sec_filings():3134 · _local():3151 · sec_parse_instance():3155 · sec_parse_labels():3195 · _humanize():3229 · _sec_label():3241 · _days():3252 · sec_revenue_breakdown():3259 · sec_kpis():3330 · _sec_folder():3394 · _sec_filing_data():3399 · get_revenue_breakdown():3426
- L3473 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():3476
- L3576 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():3579 · _sec_instant_series():3716 · _sec_periods():3764 · get_sec_quarterly():3778 · get_yf_quarterly_fin():3847 · _f_or_none():3901 · us_today():3906 · _nasdaq_earn_day():3910 · _finnhub_earn():3951 · earnings_week_start():3973 · get_earnings_week():3983 · _earn_scan():4002 · _yf_earn_dates():4014 · earnings_verdict():4036 · _earnings_info():4046 · get_earnings_info():4183 · uw_token():4223 · uw_status():4227 · _uw_get():4231 · get_uw_darkpool():4256 · text_sentiment():4350 · _mentions():4373 · _reddit_token():4390 · _reddit_posts():4407 · get_reddit_trending():4445 · _stocktwits():4469 · x_token():4498 · _gate_ok():4507 · _gate_fail():4512 · _gate_ok_reset():4519 · _gate_msg():4523 · _x_posts():4531 · finnhub_key():4566 · _finnhub_social():4570 · _score_posts():4622 · sentiment_label():4644 · hype_level():4650 · _social_sentiment():4665 · get_sentiment():4765 · sentiment_reset():4783 · news_text_score():4859 · news_type():4873 · _nitem():4885 · alphavantage_key():4897 · brave_key():4901 · _rss_news():4905 · _gated():4921 · _news_google():4939 · _news_yahoo():4945 · _news_sa():4950 · _news_nasdaq():4955 · _news_finnhub():4959 · _news_av():4980 · _brave_get():5014 · _brave_ts():5019 · _news_brave():5035 · _x_web():5051 · _sec_8k():5075 · get_wsb_top():5121 · get_stocktwits_trending():5140 · _news_scan():5159 · _news_pulse():5202 · get_news_pulse():5246 · _rate_score():5265 · hype_index():5270 · overall_sentiment():5343 · get_market_pulse():5358 · market_pulse_reset():5377 · _sec_ttm():5395 · _sec_annual():5435 · get_latest_basis():5449
- L5511 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():5556 · _finra_sym():5573 · finra_rows():5577 · _finra_si():5595 · get_share_profile():5625 · si_settlements():5674 · _mock_si():5689 · get_short_interest():5706 · si_schedule():5739
- L5752 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():5757 · _mock_vix_bars():5776 · get_vix():5795

## chart.py — 2.114 Zeilen · CHART_VERSION 5.17 · UI_VERSION 5.17
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():834 · _list_version():842 · list_versions():847 · _list_component():859 · list_available():887 · sortable_list():891 · _macro_html():1051 · _macro_version():1058 · macro_versions():1063 · _macro_component():1076
- L1108 v5.12 — Browser-Sicherung (localStorage): _vault_component():1150 · vault():1164
- L1179 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():1893 · semis_html():1898 · si_html():1903 · _ms_lt():1909 · _lt_ser():1917 · vix_data():1922 · vix_html():1969 · macro_available():2040 · macro_map():2044 · render_chart():2054 · check_alerts():2078 · alert_text():2112

## macro.py — 1.052 Zeilen · MACRO_VERSION 5.17
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():851 · load_snapshot():855 · save_snapshot():864 · _count():876 · refresh():880 · _usable():927 · _set_snap():931 · _bg_refresh():937 · start_refresh():950 · get_macro():961 · is_loading():997 · reset_cache():1002 · fmt_pct():1010 · top():1014 · profile():1023 · bin_index():1039 · status_text():1046

## worker.py — 150 Zeilen · WORKER_VERSION 5.17
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 184 Zeilen · BROKER_VERSION 5.17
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

