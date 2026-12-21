import { useLocation, useNavigate } from "react-router";
import { loginDemo, loginWithKakao } from "../api/authApi";
import kakaoIcon from "../assets/kakao-icon.svg";
import { useAuth } from "../contexts/AuthContext";

export default function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();

  const from = location.state?.from?.pathname || "/";

  // 시연 서버에서만 보이는 체험 계정 버튼 (.env 의 VITE_DEMO_LOGIN=true)
  const demoEnabled = import.meta.env.VITE_DEMO_LOGIN === "true";

  const handleDemoLogin = async () => {
    try {
      const result = await loginDemo();
      await login(result.access_token);
      navigate(from, { replace: true });
    } catch (error) {
      console.error("체험 계정 로그인 실패:", error);
      alert("체험 계정으로 로그인하지 못했습니다.");
    }
  };

  // 카카오 로그인
  const handleLogin = () => {
    if (!window.Kakao) {
      alert('카카오 SDK가 로드되지 않았습니다.');
      return;
    }

    if (!window.Kakao.isInitialized()) {
      // 서버가 index.html 에 채워 준 키를 먼저 쓰고, 없으면 빌드 때의 환경변수를 씁니다.
      const kakaoKey =
        document.querySelector('meta[name="kakao-js-key"]')?.content ||
        import.meta.env.VITE_KAKAO_JAVASCRIPT_KEY;
      window.Kakao.init(kakaoKey);
    }

    window.Kakao.Auth.login({
      success: async (authObj) => {
        try {
          // 로그인 성공 후 Access Token 가져오기
          const accessToken = authObj.access_token;

          // 백엔드에 토큰 전달
          const result = await loginWithKakao(accessToken);

          login(result.access_token);

          // 원래 페이지로 이동
          navigate(from, { replace: true });
        } catch (error) {
          console.error("백엔드 로그인 실패:", error);
          alert("로그인 처리에 실패했습니다.");
        }
      },

      fail: (error) => {
        console.error("카카오 로그인 실패:", error);
        alert("카카오 로그인에 실패했습니다.");
      }
    });
  };

  return (
    <div className="login-page">
      <div className="login-card">
        <h1>Route-ON</h1>
        <p>영업시간과 이동시간을 반영한 코스를 만들어 보세요.</p>
        <button onClick={handleLogin} aria-label="카카오로 로그인">
          <img src={kakaoIcon} alt="카카오로 로그인" />
        </button>
        {demoEnabled && (
          <>
            <div className="login-divider">또는</div>
            <button className="demo-login-button" onClick={handleDemoLogin}>
              체험 계정으로 둘러보기
            </button>
            <p className="login-note">카카오 로그인 없이 모든 기능을 써 볼 수 있어요. 체험 계정은 방문자가 함께 씁니다.</p>
          </>
        )}
      </div>
    </div>
  );
}
